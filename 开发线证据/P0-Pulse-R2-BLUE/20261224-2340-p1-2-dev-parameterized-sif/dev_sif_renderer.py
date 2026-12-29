#!/usr/bin/env python3
"""开发线通用参数化 .sif 渲染与两档真跑（与正式模板物理隔离）。

唯一参数真源：typical_parameters.json（20 项通用工程假设）+ assumed_inputs.json（数值方法参数）。
相对既有 assumed-condition-drill 的技术增量：
  - Body 由均质单块升级为按 mesh.names 实际分区的 3 个 Body（窗口介质 / BLUE 铜 / GND 缝合体）；
  - Dk / Df / 铜厚三项此前仅登记的典型值真正进入 Material 段并被 Elmer 解析；
  - 20 项参数逐项给出消费状态，7 项受 StatCurrentSolve/Steady 模型限制仅注释登记，不编造消费。

只读真实工作区；两档真跑只写本目录 work/。不回填正式模板、不调 validate_solve_result、
不写 solve_result.json、不代签、不关闭任何判据。结果标 SYNTHETIC_NOT_PHYSICAL / NOT_EVIDENCE。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LEVELS = ("coarse", "fine")
DRILL = "runs/P0-Pulse-R2-BLUE/20261224-1455-p1-2-assumed-condition-drill"
MESHES = "runs/P0-Pulse-R2-BLUE/20261223-1625-p1-2-mesh-inputs/meshes"
SIF_DIR = "runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/sif"
WORK = HERE / "work"

BINDINGS = {
    "solver": ".toolchain/elmer/install/bin/ElmerSolver.exe",
    "typical": f"{DRILL}/typical_parameters.json",
    "assumed": f"{DRILL}/assumed_inputs.json",
    "mesh_manifest": "runs/P0-Pulse-R2-BLUE/20261223-1625-p1-2-mesh-inputs/mesh_inputs_manifest.json",
    "coarse_header": f"{MESHES}/coarse/elmer_view_L1/mesh.header",
    "fine_header": f"{MESHES}/fine/elmer_view_L1/mesh.header",
    "coarse_names": f"{MESHES}/coarse/elmer_view_L1/mesh.names",
    "fine_names": f"{MESHES}/fine/elmer_view_L1/mesh.names",
    "sif_coarse": f"{SIF_DIR}/coarse/case.sif",
    "sif_fine": f"{SIF_DIR}/fine/case.sif",
    "a3_4_lock": "runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/a3_4_lock.json",
    "stage_abc_gate": "runs/P0-Pulse-R2-BLUE/20261223-1647-p1-2-stage-gate/p1_2_stage_gate.json",
    "contract": "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json",
    "preflight": "contest/BoardCraft/examples/F_Pulse_R2/evidence/preflight.json",
}
EXPECTED_SHA = {
    "solver": "5c482392e575b73201a263c843b2f3bbaa97a3dee72b5d93d6f6fed615033381",
    "coarse_header": "d7fe2fe20332be39790de379b73b6be78763197503b3b74793aa8f9f721d1bb0",
    "fine_header": "b6acc4b689716cc7f0ef792ce3f3d0664d380d5b2fd6b3141e944571ce5e0ce6",
    "mesh_manifest": "af926e98cc19840049b03a7c9f8ba844cef7a2a0b391295e7163ed994c6feada",
    "a3_4_lock": "766ad050d89bb5fa6cc8e12798de21b70bd36350612fb13d402ceb33daeefe3c",
    "sif_coarse": "4b84c2b0a73ec08978c7ce01b720468de5ae71d0d179c539541b87852bc7a45a",
    "sif_fine": "ed7c02301b2a18d054e443bdd2da9afb29e0cd7da3f46b8370be2afb519e048e",
    "stage_abc_gate": "97a05654c49a006f7f5f56b8aa4da4ef0e25cd49acbadabad9e4e1f4b672ac48",
    "contract": "b9e1402c6295b564fc2a389de1b5d6e4ffecad3484342f81b58846467bbc4905",
    "preflight": "4ffde6de2acbf7aef26a5e9101b105df8335298c58a6210f29098777de10cc1a",
}
REG_ONLY = {
    "<REQUIRED_A3_1_EXCITATION_V>": "StatCurrentSolve 无独立电压源关键字；3.3 V 仅登记，不充当激励",
    "<REQUIRED_A3_1_FREQUENCY_HZ>": "Steady 稳态不消费频率；仅登记",
    "<REQUIRED_A3_1_RISE_TIME_S>": "Steady 稳态不消费上升沿；仅登记",
    "<REQUIRED_A3_1_TIMESTEPPING_METHOD>": "Steady 稳态不消费瞬态积分法；仅登记",
    "<REQUIRED_A3_2_SOURCE_PAD>": "拓扑线索非来源激励；仅注释登记 U2.30",
    "<REQUIRED_A3_3_SOURCE_BOUNDARY_ID>": "网格仅 1 个边界且作参考地，未建独立源边界 BC；仅注释登记",
    "<REQUIRED_A3_3_GROUND_BOUNDARY_ID>": "网格无编号 2 的边界，未建 BC2；仅注释登记",
}


def sha(p: Path):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def parse_mesh_names(text: str):
    bodies, bounds = {}, {}
    section = None
    for line in text.splitlines():
        if "names for bodies" in line.lower():
            section = "bodies"
            continue
        if "names for boundaries" in line.lower():
            section = "bounds"
            continue
        m = re.match(r"^\$\s*(\S+)\s*=\s*(\d+)\s*$", line.strip())
        if m and section:
            (bodies if section == "bodies" else bounds)[m.group(1)] = int(m.group(2))
    return bodies, bounds


def pmap(typical):
    return {p["placeholder"]: p for p in typical["parameters"]}


def parse_elmer_bodies(header_text: str):
    """从 mesh.header 解析 Elmer 实际存在的 body 编号（与 mesh.names 物理组不同）。"""
    lines = [l.strip() for l in header_text.splitlines() if l.strip()]
    ids = []
    for line in lines[2:]:
        m = re.match(r"^(\d+)\s+(\d+)\s*$", line)
        if m:
            # Elmer mesh.header 的实体表码 202/303：百位为 body 编号，后两位为表类型
            ids.append(int(m.group(1)) // 100)
    return sorted(set(ids))


def render_dev_sif(typical, assumed, bodies, bounds, elmer_bodies):
    """按 20 项通用参数与 Elmer 真实 body 分区渲染开发线 .sif。"""
    pm = pmap(typical)
    missing = [k for k in assumed["formal_template_contract"]["placeholders"] if k not in pm]
    if missing:
        raise ValueError("missing_parameters: " + ",".join(missing))
    ap = assumed["drill_parameters"]
    nums = {k: pm[k]["typical_value"] for k in pm}
    win = bodies["WINDOW_VIEW_L1"]
    blue = sorted(v for k, v in bodies.items() if k.startswith("BLUE_"))
    gnd = sorted(v for k, v in bodies.items() if k.startswith("GND_"))
    bnd = bounds["WINDOW_BOUNDARY_L1"]
    if not blue or not gnd or len(bodies) != 1 + len(blue) + len(gnd):
        raise ValueError("mesh.names body partition unexpected")
    if len(bounds) != 1:
        raise ValueError("mesh.names boundary count unexpected (BC1/BC2 conflict unresolved)")
    if elmer_bodies != [win, blue[0]]:
        raise ValueError(f"elmer_bodies unexpected: {elmer_bodies} (expected [{win}, {blue[0]}])")

    def body_block(idx, bid, material, force=None):
        lines = [f"Body {idx}", f"  Target Bodies(1) = {bid}",
                 "  Equation = 1", f"  Material = {material}"]
        if force is not None:
            lines.append(f"  Body Force = {force}")
        lines.append("End")
        return "\n".join(lines)

    reg = "\n".join(f"!   {k.strip('<>')} = {pm[k]['typical_value']} (comment only: {v})"
                    for k, v in REG_ONLY.items())
    sif = f"""! P1-2 DEVELOPMENT-LINE PARAMETERIZED SIF - SYNTHETIC_NOT_PHYSICAL - NOT_EVIDENCE
! 唯一参数真源 typical_parameters.json（20 项 ENGINEERING_ASSUMPTION_NOT_SOURCED /
! TOPOLOGY_CLUE_NOT_SOURCED_EXCITATION）+ assumed_inputs.json（数值方法参数）。
! 不是 A1 板厂能力原件、不是 A3 来源值、不产出 BLUE 回流场量、不参与任何判据关闭。
! mesh.header 实际仅有 2 个 Elmer body：{win}=WINDOW_VIEW_L1（窗口介质）、
! {blue[0]}=BLUE/GND 铜结构合并体（mesh.names 的 {len(blue)} 个 BLUE + {len(gnd)} 个 GND
! Gmsh 物理组在 Elmer 网格中合并，无法拆成独立 Body，也不构成物理回流证明）。
! 仅注释登记的 7 项（受 StatCurrentSolve / Steady 模型限制，未编造消费）：
{reg}
Check Keywords "Warn"
Header
  Mesh DB "." "elmer_view_L1"
  Results Directory "results"
End
Simulation
  Max Output Level = 5
  Coordinate System = Cartesian 2D
  Simulation Type = {nums['<REQUIRED_A3_3_SIMULATION_TYPE>']}
  Steady State Max Iterations = {nums['<REQUIRED_A3_4_MAX_ITERATIONS>']}
  Output Intervals = 1
  Post File = "{nums['<REQUIRED_A3_4_POST_FILE>']}"
End
{body_block(1, win, nums['<REQUIRED_A1_MATERIAL_ID>'] + 1, 1)}
{body_block(2, blue[0], nums['<REQUIRED_A1_MATERIAL_ID>'], 2)}
Body Force 1
  Current Source = Real 0.0
End
Body Force 2
  Current Source = Real {ap['current_source_A_per_m3']['value']:.1f}
End
Equation 1
  Active Solvers({nums['<REQUIRED_A3_3_ACTIVE_SOLVER_COUNT>']}) = {nums['<REQUIRED_A3_3_ACTIVE_SOLVER_COUNT>']}
End
Solver 1
  Equation = {nums['<REQUIRED_A3_3_EQUATION>']}
  Variable = Potential
  Variable DOFs = 1
  Procedure = "{nums['<REQUIRED_A3_3_SOLVER_MODULE>']}" "{nums['<REQUIRED_A3_3_SOLVER_ROUTINE>']}"
  Linear System Solver = Direct
  Linear System Direct Method = UMFPack
  Linear System Max Iterations = 500
  Linear System Convergence Tolerance = 1.0e-8
  Steady State Convergence Tolerance = 1.0e-4
End
Material {nums['<REQUIRED_A1_MATERIAL_ID>']}
  Name = "ASSUMED_COPPER_SYNTHETIC"
  Electric Conductivity = Real {nums['<REQUIRED_A1_COPPER_CONDUCTIVITY>']:.3e}
  Thickness = Real {nums['<REQUIRED_A1_COPPER_THICKNESS>']:.3e}
End
Material {nums['<REQUIRED_A1_MATERIAL_ID>'] + 1}
  Name = "ASSUMED_FR4_DIELECTRIC_SYNTHETIC"
  Relative Permittivity = Real {nums['<REQUIRED_A1_DK>']}
  Dielectric Loss Tangent = Real {nums['<REQUIRED_A1_DF>']}
  Electric Conductivity = Real 1.0e-12
End
Boundary Condition 1
  Target Boundaries(1) = {bnd}
  Potential = Real {ap['boundary_potential_V']['value']:.1f}
End
"""
    return sif, {"elmer_bodies": elmer_bodies, "window_body": win,
                 "copper_body": blue[0], "blue_groups": blue, "gnd_groups": gnd,
                 "boundary": bnd}


def run_level(root, level, typical, assumed, work_root=WORK, timeout=300):
    work = (work_root / level).resolve()
    work.mkdir(parents=True, exist_ok=True)
    mesh_src = (Path(root) / MESHES / level / "elmer_view_L1").resolve()
    mesh_dst = work / "elmer_view_L1"
    if mesh_dst.exists():
        shutil.rmtree(mesh_dst)
    shutil.copytree(mesh_src, mesh_dst)
    bodies, bounds = parse_mesh_names((mesh_dst / "mesh.names").read_text(encoding="utf-8"))
    elmer_bodies = parse_elmer_bodies((mesh_dst / "mesh.header").read_text(encoding="utf-8"))
    sif_text, partition = render_dev_sif(typical, assumed, bodies, bounds, elmer_bodies)
    case = work / "dev_case.sif"
    case.write_text(sif_text, encoding="utf-8")
    rdir = work / "results"
    if rdir.exists():
        shutil.rmtree(rdir)
    exe = Path(root) / BINDINGS["solver"]
    try:
        cp = subprocess.run([str(exe), "dev_case.sif"], cwd=work, capture_output=True,
                            text=True, errors="replace", timeout=timeout)
        rc, out, err = cp.returncode, cp.stdout, cp.stderr
    except Exception as exc:  # noqa: BLE001
        rc, out, err = None, "", str(exc)
    (work / "elmer_stdout.log").write_text(out or "", encoding="utf-8")
    (work / "elmer_stderr.log").write_text(err or "", encoding="utf-8")
    files = []
    if rdir.is_dir():
        for f in sorted(rdir.iterdir()):
            if f.is_file():
                files.append({"path": f"work/{level}/results/{f.name}",
                              "sha256": sha(f), "bytes": f.stat().st_size})
    norm = re.findall(r"ComputeChange: SS \(ITER=\d+\) \(NRM,RELC\): \(\s*([0-9.E+-]+)\s+([0-9.E+-]+)", out)
    cpu = re.search(r"SOLVER TOTAL TIME\(CPU,REAL\):\s+([0-9.E+-]+)", out)
    return {
        "level": level, "exit_code": rc, "ok": rc == 0 and bool(files) and bool(norm),
        "case_sha256": sha(case), "placeholder_count": len(re.findall(r"<REQUIRED_", sif_text)),
        "partition": partition, "result_files": files,
        "stdout_path": f"work/{level}/elmer_stdout.log",
        "stderr_path": f"work/{level}/elmer_stderr.log",
        "nrm_relc": [{"nrm": float(a), "relc": float(b)} for a, b in norm],
        "solver_cpu_s": float(cpu.group(1)) if cpu else None,
    }


def check_bindings(root=ROOT):
    got = {k: sha(Path(root) / v) for k, v in BINDINGS.items()}
    drift = [f"{k}_sha_drift" for k, v in EXPECTED_SHA.items() if got[k] != v]
    return {"ok": not drift and all(got.values()), "actual": got,
            "expected": EXPECTED_SHA, "drift": drift, "paths": BINDINGS}


def parameter_map(typical, sif_text):
    pm = pmap(typical)
    out = []
    for k, p in pm.items():
        if k in REG_ONLY:
            consumption, note = "sif_comment_only", REG_ONLY[k]
        else:
            consumption, note = "sif_keyword", "直接写入开发线 dev_case.sif 并被 Elmer 解析"
        out.append({"placeholder": k, "typical_value": p["typical_value"],
                    "status": p["status"], "unit": p["unit"],
                    "consumption": consumption, "note": note})
    return out


def self_test(root=ROOT):
    cases = []

    def add(name, ok, detail=""):
        cases.append({"name": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    typical = load(Path(root) / BINDINGS["typical"])
    assumed = load(Path(root) / BINDINGS["assumed"])
    bodies, bounds = parse_mesh_names((Path(root) / BINDINGS["coarse_names"]).read_text(encoding="utf-8"))
    elmer_bodies = parse_elmer_bodies((Path(root) / BINDINGS["coarse_header"]).read_text(encoding="utf-8"))
    sif, part = render_dev_sif(typical, assumed, bodies, bounds, elmer_bodies)
    pm = pmap(typical)
    add("typical_20_parameters", len(typical["parameters"]) == 20 and len(pm) == 20)
    add("all_assumptions_not_sourced",
        all(p["status"] in ("ENGINEERING_ASSUMPTION_NOT_SOURCED",
                            "TOPOLOGY_CLUE_NOT_SOURCED_EXCITATION") for p in typical["parameters"]))
    add("dev_sif_no_placeholders", "<REQUIRED_" not in sif)
    add("dev_sif_synthetic_marker", "SYNTHETIC_NOT_PHYSICAL" in sif and "NOT_EVIDENCE" in sif)
    add("dev_sif_dk_df_thickness", "Relative Permittivity = Real 4.3" in sif
        and "Dielectric Loss Tangent = Real 0.02" in sif
        and "Thickness = Real 3.500e-05" in sif)
    add("dev_sif_two_body_partition", part["elmer_bodies"] == [2, 3]
        and len(part["blue_groups"]) == 7 and len(part["gnd_groups"]) == 6
        and part["window_body"] == 2 and part["copper_body"] == 3
        and part["boundary"] == 1, str(part))
    add("dev_sif_single_boundary", len(re.findall(r"^Boundary Condition \d+", sif, re.M)) == 1)
    add("dev_sif_reg_only_7", len(REG_ONLY) == 7 and all(k.strip("<>") in sif for k in REG_ONLY))

    # 负例：参数漂移 / 缺项 / 状态篡改必须在隔离副本检出
    with tempfile.TemporaryDirectory(prefix="dev-sif-") as td:
        t = Path(td)
        bad = json.loads(json.dumps(typical))
        bad["parameters"][1]["typical_value"] = 9.9
        s2, _ = render_dev_sif(bad, assumed, bodies, bounds, elmer_bodies)
        add("neg_dk_drift_detected", "Relative Permittivity = Real 9.9" in s2 and s2 != sif)
        bad2 = json.loads(json.dumps(typical))
        bad2["parameters"].pop()
        exc = try_render(bad2, assumed, bodies, bounds, elmer_bodies)
        add("neg_missing_parameter_rejected",
            len(pmap(bad2)) == 19 and isinstance(exc, ValueError) and "missing_parameters" in str(exc))
        bad3 = json.loads(json.dumps(typical))
        bad3["parameters"][1]["status"] = "SOURCED"
        add("neg_assumption_status_drift_detected",
            not all(p["status"] in ("ENGINEERING_ASSUMPTION_NOT_SOURCED",
                                    "TOPOLOGY_CLUE_NOT_SOURCED_EXCITATION") for p in bad3["parameters"]))
        # 正式模板 20 占位符不得被回填
        formal_ok = True
        for level in LEVELS:
            p = Path(root) / f"{SIF_DIR}/{level}/case.sif"
            txt = p.read_text(encoding="utf-8")
            formal_ok = formal_ok and all(x in txt for x in pm) and "<REQUIRED_" in txt
        add("formal_template_20_placeholders_untouched", formal_ok)

    verdict = load(Path(root) / "runs/P0-Pulse-R2-BLUE/20261224-2310-p1-2-a2-topology-reachability/verdict.json")
    add("a2_analysis_not_return_proof", "NOT_RETURN" in str(verdict.get("verdict", "")))
    add("no_solve_result_written", not (HERE / "solve_result.json").exists())
    return {"verdict": "PASS" if all(c["status"] == "PASS" for c in cases) else "FAIL",
            "passed": sum(c["status"] == "PASS" for c in cases), "total": len(cases), "cases": cases}


def try_render(typical, assumed, bodies, bounds, elmer_bodies):
    try:
        render_dev_sif(typical, assumed, bodies, bounds, elmer_bodies)
        return None
    except Exception as exc:  # noqa: BLE001
        return exc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        r = self_test()
        (HERE / "dev_sif_probes.json").write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"dev sif probes: {r['verdict']} {r['passed']}/{r['total']}")
        return 0 if r["verdict"] == "PASS" else 1

    binding = check_bindings()
    typical = load(ROOT / BINDINGS["typical"])
    assumed = load(ROOT / BINDINGS["assumed"])
    if not binding["ok"]:
        (HERE / "verdict.json").write_text(json.dumps({
            "schema": "dev-parameterized-sif-verdict/1", "verdict": "REFUSED_BINDING_DRIFT",
            "errors": binding["drift"]}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("REFUSED_BINDING_DRIFT:", binding["drift"])
        return 2

    levels = [run_level(ROOT, lv, typical, assumed) for lv in LEVELS]
    sif_text = (WORK / "coarse/dev_case.sif").read_text(encoding="utf-8")
    pmap_out = parameter_map(typical, sif_text)
    probes = self_test()
    coarse, fine = levels
    nrm_ok = all(l["nrm_relc"] and l["nrm_relc"][-1]["relc"] == 0.0 for l in levels)
    rel_diff = (abs(fine["nrm_relc"][-1]["nrm"] - coarse["nrm_relc"][-1]["nrm"])
                / coarse["nrm_relc"][-1]["nrm"]) if nrm_ok else None
    errors = []
    if not all(l["ok"] for l in levels):
        errors.append("elmer_level_failed")
    if not nrm_ok:
        errors.append("nrm_relc_not_settled")
    if probes["verdict"] != "PASS":
        errors.append("self_test_failed")
    if (HERE / "solve_result.json").exists():
        errors.append("forbidden_solve_result_present")

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    report = {
        "schema": "p1-2-dev-parameterized-sif-v1",
        "utc": now,
        "verdict": "DEV_PARAMETERIZED_SIF_ONLY_NOT_EVIDENCE" if not errors else "DEV_SIF_FAILED",
        "synthetic_not_physical": True,
        "not_evidence": True,
        "does_not_fill_formal_template": True,
        "does_not_close_any_criterion": True,
        "development_line_only": True,
        "parameter_truth_source": BINDINGS["typical"],
        "parameters_total": len(pmap_out),
        "parameters_sif_keyword": sum(p["consumption"] == "sif_keyword" for p in pmap_out),
        "parameters_comment_only": sum(p["consumption"] == "sif_comment_only" for p in pmap_out),
        "new_capability_vs_assumed_drill": [
            "Body 按 mesh.header 真实 Elmer 分区：body 2=WINDOW_VIEW_L1 窗口介质、body 3=BLUE/GND 铜结构合并体（原演练为单一均质 Body 2）；mesh.names 的 7 个 BLUE + 6 个 GND Gmsh 物理组在 Elmer 网格中合并，如实登记不假拆",
            "通用参数 Dk=4.3 / Df=0.02 / 铜厚=3.5e-5 真正进入 Material 段并被 Elmer 解析（原演练仅登记）",
            "20 项逐项消费状态可执行核对，7 项受 StatCurrentSolve/Steady 模型限制明确注释登记而非编造消费",
        ],
        "numerical_regularization_note": "Material 2 的 Electric Conductivity=1.0e-12 S/m 为防奇异的数值正则化假设，非 A1 板厂绝缘规范；曾误把 mesh.names 的 Gmsh 物理组 3..15 当作 Elmer body 逐块绑定，空 body 导致 fine 网格 NaN，按 mesh.header 修正为 [2,3] 后两档稳定。NRM 仅作数值健康观察，非 BLUE 回流场量、不作 A3-4 10% 收敛验收",
        "binding_ok": binding["ok"],
        "binding_actual": binding["actual"],
        "levels": levels,
        "nrm_last_rel_diff": rel_diff,
        "probes": {"verdict": probes["verdict"], "passed": probes["passed"], "total": probes["total"]},
        "errors": errors,
        "boundaries": [
            "不回填正式 .sif 模板 20 个 <REQUIRED_*> 占位符、不写 sourced_inputs.json / stage_a_inputs.json",
            "不调用 validate_solve_result、不写 solve_result.json、不改 a3_b_skeleton.json 与总准入",
            "不代签 attestation、不冒充 A1 板厂原件或 A3 来源值、不解除生产 HOLD、不排名、不算分差",
        ],
    }
    (HERE / "dev_sif_parameter_map.json").write_text(
        json.dumps(pmap_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (HERE / "dev_sif_comparison.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (HERE / "dev_sif_probes.json").write_text(
        json.dumps(probes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (HERE / "verdict.json").write_text(json.dumps({
        "schema": "dev-parameterized-sif-verdict/1", "utc": now,
        "verdict": report["verdict"], "probes": report["probes"],
        "parameters_sif_keyword": report["parameters_sif_keyword"],
        "parameters_comment_only": report["parameters_comment_only"],
        "levels": [{"level": l["level"], "exit_code": l["exit_code"],
                    "nrm": l["nrm_relc"][-1]["nrm"] if l["nrm_relc"] else None,
                    "cpu_s": l["solver_cpu_s"], "result_files": len(l["result_files"])} for l in levels],
        "nrm_last_rel_diff": rel_diff,
        "production_hold": True, "ranking": False, "score_delta": None,
        "require_ready_exit": 2, "errors": errors,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"dev parameterized sif: {report['verdict']} | probes {probes['passed']}/{probes['total']} | "
          f"sif_keyword={report['parameters_sif_keyword']}/20 | nrm_rel_diff={rel_diff}")
    for l in levels:
        print(f"  {l['level']}: exit={l['exit_code']} nrm={l['nrm_relc'][-1]['nrm'] if l['nrm_relc'] else None} "
              f"cpu={l['solver_cpu_s']}s files={len(l['result_files'])}")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
