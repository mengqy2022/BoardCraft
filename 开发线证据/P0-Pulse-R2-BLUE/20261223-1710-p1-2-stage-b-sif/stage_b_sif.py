#!/usr/bin/env python3
"""P1-2 A3-4 求解器/网格/容差锁定 + 阶段 B 参数化 Elmer .sif 模板生成器。

边界（不可越过）：
  - 只锁定 A3-4 工具链与数值方法预设；A1 板厂能力原件与 A3-1..A3-3 有来源物理值仍全缺。
  - 不修改 15:18 骨架 a3_b_skeleton.json（保持 filled_values=0 与 SHA 9615a183...），
    不破坏 mesh_inputs_manifest.json / stage_c_plan.json / p1_2_stage_gate.json 的哈希绑定链。
  - .sif 只含结构与 <REQUIRED_A1_*> / <REQUIRED_A3_*> 占位符，不含任何物理数值或场量；
    实测 ElmerSolver 对模板必然拒解，绝不产出场求解结果。
  - 用户明示的 GND 结构口径仅作模型假设登记，不是激励、材料或回流证明。

主运行：输出 a3_4_lock.json、sif/{coarse,fine}/case.sif、sif_template_manifest.json。
--self-test：输出 sif_template_probes.json 与 sif_refusal_check.json（隔离目录真跑拒解）。
"""
import argparse
import copy
import hashlib
import json
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNS = ROOT / "runs/P0-Pulse-R2-BLUE"
SKELETON = RUNS / "20261223-1518-p1-2-a3-b-skeleton/a3_b_skeleton.json"
MESH_MANIFEST = RUNS / "20261223-1625-p1-2-mesh-inputs/mesh_inputs_manifest.json"
BUILD_PROVENANCE = ROOT / ".toolchain/elmer/build_provenance.json"
ELMER_SOLVER = ROOT / ".toolchain/elmer/install/bin/ElmerSolver.exe"
ELMER_LICENSE = ROOT / ".toolchain/elmer/elmerfem-26.2.1/LICENSE.md"

EXPECTED_PCB_SHA = "2e186399c2d2df3456c3bb820daac289cdf39eb3c32e5c9359c0058f2a280ab3"
EXPECTED_A2_SHA = "833c285a144c14e354afa265f8cf4c897ce3f89e7cc687da8183fef94476b673"
EXPECTED_SKELETON_SHA = "cbe069e78967dc43334edb3a8f47869d128bfd2e9e497097a013812f2af6ad84"
EXPECTED_MESH_MANIFEST_SHA = "af926e98cc19840049b03a7c9f8ba844cef7a2a0b391295e7163ed994c6feada"
EXPECTED_SOLVER_SHA = "5c482392e575b73201a263c843b2f3bbaa97a3dee72b5d93d6f6fed615033381"

SCHEMA_LOCK = "p1-2-a3-4-toolchain-lock-v1"
SCHEMA_MANIFEST = "p1-2-stage-b-sif-template-manifest-v1"
QUANTITIES = ("return_impedance_ohm", "peak_current_density_A_per_m2", "return_path_length_mm")
PRESET_TOLERANCE_PCT = 10.0
PLACEHOLDER_RE = re.compile(r"<REQUIRED_[A-Z0-9_]+>")
FORBIDDEN_PHYSICS_RE = re.compile(
    r"(?:Relative Permittivity|Dielectric Loss Tangent|Frequency|Excitation|Amplitude|Rise Time)"
    r"\s*=\s*[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", re.IGNORECASE)


def sha(p):
    p = Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def rel(p, root=ROOT):
    return Path(p).resolve().relative_to(Path(root).resolve()).as_posix()


def is_sha(v):
    return isinstance(v, str) and re.fullmatch(r"[0-9a-f]{64}", v) is not None


def validate_bindings(root=ROOT):
    """校验全链只读绑定；返回 (bindings, errors)。任何漂移即拒绝构建。"""
    rel_paths = {
        "pcb": "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/pcb/PCB1.epcb2",
        "a2_geometry": "runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.json",
        "skeleton": "runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/a3_b_skeleton.json",
        "mesh_manifest": "runs/P0-Pulse-R2-BLUE/20261223-1625-p1-2-mesh-inputs/mesh_inputs_manifest.json",
        "build_provenance": ".toolchain/elmer/build_provenance.json",
        "elmer_solver": ".toolchain/elmer/install/bin/ElmerSolver.exe",
        "elmer_license": ".toolchain/elmer/elmerfem-26.2.1/LICENSE.md",
    }
    got = {k: sha(Path(root) / rel_p) for k, rel_p in rel_paths.items()}
    errors = []
    expected = {"pcb": EXPECTED_PCB_SHA, "a2_geometry": EXPECTED_A2_SHA,
                "skeleton": EXPECTED_SKELETON_SHA, "mesh_manifest": EXPECTED_MESH_MANIFEST_SHA,
                "elmer_solver": EXPECTED_SOLVER_SHA}
    for k, v in expected.items():
        if got[k] != v:
            errors.append(f"{k}_sha_drift: expected {v[:12]} got {str(got[k])[:12]}")
    if any(v is None for v in got.values()):
        errors.append("missing_bound_input")
    if got["build_provenance"] is not None:
        prov = load(Path(root) / rel_paths["build_provenance"])
        if (prov.get("artifacts", {}).get("ElmerSolver.exe", {}).get("sha256")
                != EXPECTED_SOLVER_SHA):
            errors.append("build_provenance_solver_sha_mismatch")
    return {"paths": rel_paths, "sha256": got}, errors


def validate_lock(lock):
    """校验 A3-4 锁定记录：容差正数、求解器 SHA 固定、不越界声称已求解。"""
    errors = []
    tol = lock.get("convergence_tolerance", {}).get("pct", {})
    if set(tol) != {q + "_pct" for q in QUANTITIES} or any(
            not isinstance(tol.get(q + "_pct"), (int, float)) or tol[q + "_pct"] <= 0
            for q in QUANTITIES):
        errors.append("invalid_tolerance")
    if lock.get("solver", {}).get("executable_sha256") != EXPECTED_SOLVER_SHA:
        errors.append("solver_sha_not_locked")
    if not lock.get("original_skeleton_untouched") or lock.get("original_skeleton_filled_values") != 0:
        errors.append("skeleton_boundary_drift")
    if not lock.get("does_not_prove"):
        errors.append("missing_boundary_declaration")
    return {"ok": not errors, "errors": errors}


def make_a3_4_lock(bindings, root=ROOT):
    def rp(p):
        return Path(root) / Path(p).relative_to(ROOT)

    prov = load(rp(BUILD_PROVENANCE))
    mm = load(rp(MESH_MANIFEST))
    sk = load(rp(SKELETON))
    lic = rp(ELMER_LICENSE).read_text(encoding="utf-8", errors="replace")
    levels = {}
    for lv in mm["levels"]:
        levels[lv["id"]] = {
            "mesh_size_mm": lv["mesh_size_mm"],
            "nodes_total": lv["nodes_total"],
            "elements_total": lv["elements_total"],
            "boundary_elements_total": sum(v["elmer_boundary_elements"] for v in lv["views"]),
            "views": [v["layer"] for v in lv["views"]],
        }
    return {
        "schema": SCHEMA_LOCK,
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "slot_id": "A3-4",
        "slot_name": "求解器名称 / 版本、网格与收敛判据",
        "status": "LOCKED_TOOLCHAIN_PRESET_NOT_SOURCED_PHYSICS",
        "locked": True,
        "original_skeleton_untouched": True,
        "original_skeleton_sha256": EXPECTED_SKELETON_SHA,
        "original_skeleton_filled_values": sk["a3_excitation_and_boundaries"]["filled_values"],
        "note": "A3-4 锁定于独立证据文件；15:18 骨架不改动，A3-1..A3-3 仍无来源值。",
        "solver": {
            "name": "ElmerSolver",
            "version": prov["source_package"]["runtime_version_string"],
            "source_release": prov["source_package"]["release"],
            "source_package_sha256": prov["source_package"]["sha256"],
            "license": "GPL-2.0",
            "license_file": rel(ELMER_LICENSE),
            "license_file_sha256": bindings["sha256"]["elmer_license"],
            "license_declared_in_file": "GNU GENERAL PUBLIC LICENSE" in lic and "Version 2" in lic,
            "executable": rel(ELMER_SOLVER),
            "executable_sha256": EXPECTED_SOLVER_SHA,
            "build_provenance": rel(BUILD_PROVENANCE),
            "build_provenance_sha256": bindings["sha256"]["build_provenance"],
            "input_format": "Elmer .sif (ASCII) + ElmerGrid mesh",
            "standard_case_verification": {
                "case": prov["standard_case_verification"]["case"],
                "elmersolver_exit": prov["standard_case_verification"]["elmersolver_exit"],
                "result": prov["standard_case_verification"]["result"],
                "relative_error": prov["standard_case_verification"]["relative_error"],
                "scope": "仅证明本地编译求解器可运行，不构成 BLUE 场求解证据",
            },
        },
        "mesh_settings": {
            "generator": "gmsh 4.15.0 -> ElmerGrid " + mm["tools"]["elmergrid_version"],
            "refinement_ratio": mm["mesh_method_parameters"]["refinement_ratio"],
            "adaptive_refinement": False,
            "levels": levels,
            "model_scope": mm["mesh_method_parameters"]["model"],
        },
        "convergence_tolerance": {
            "origin": "ENGINEERING_PRESET_BY_ASSISTANT_2026-12-23_PENDING_OWNER_SIGNOFF",
            "owner_confirmed": False,
            "rule": "两档网格各关键量相对差（除以较大值）均 <= 本明示容差；不得为 0 或负。",
            "pct": {q + "_pct": PRESET_TOLERANCE_PCT for q in QUANTITIES},
        },
        "required_before_run": [
            "A1 板厂能力版本原件 + attestation（层叠 / Dk / Df / 铜厚 / 阻焊）",
            "A3-1 有来源的激励波形 / 频率 / 上升沿",
            "A3-2 有来源的端口定义（U2.30 源 / R8.1 负载 / 参考地）",
            "A3-3 有来源的边界条件与求解域（相对 200 mil 窗口）",
            "求解责任人对 10% 收敛容差的明示确认，并把 A3-4 回填入骨架",
            "两档网格逐档原始数据、求解器日志、输入文件 SHA-256",
            "grounding_policy_acknowledged=true（L1/L2 双面 GND 铺铜 + 缝合过孔模型假设）",
        ],
        "grounding_policy_model_assumption": (
            "按用户 2026-12-23 15:18 明示：L1/L2 双面 GND 铺铜，GND 过孔缝合两面铜片；"
            "非逐信号专用回流过孔模型。仅描述拓扑/直流连续性，不证明高频回流路径/阻抗/EMC。"
        ),
        "does_not_prove": [
            "BLUE 回流阻抗 / 电流密度 / 回流路径长度等任何场量数值",
            "BLUE 近端回流已证实或证伪",
            "可投板 / 可排名 / 分差 / 生产放行",
        ],
        "bindings": bindings,
    }


def render_sif(level_id, lock, mesh_manifest):
    """生成一档参数化 .sif 模板：结构完整，所有物理与未定求解参数均为占位符。"""
    lv = next(x for x in mesh_manifest["levels"] if x["id"] == level_id)
    solver = lock["solver"]
    tol = lock["convergence_tolerance"]["pct"]
    return "\n".join([
        "! P1-2 BLUE near-region ElmerSolver PARAMETRIC TEMPLATE (NOT EXECUTABLE)",
        f"! Mesh level: {level_id} ({lv['mesh_size_mm']} mm, {lv['elements_total']} elements, "
        f"{lv['nodes_total']} nodes)",
        f"! A3-4 locked toolchain: {solver['name']} {solver['version']}",
        f"! A3-4 executable sha256: {solver['executable_sha256']}",
        f"! A3-4 preset convergence tolerance (pct): "
        + ", ".join(f"{k}={v}" for k, v in tol.items()),
        "! A1 board-fab stackup and A3-1..A3-3 excitation/port/boundary values are NOT filled.",
        "! Do NOT replace <REQUIRED_*> placeholders from guesses, design back-calculation or typical curves.",
        "! Grounding model assumption (user 2026-12-23 15:18): L1/L2 dual GND pours + stitching vias,",
        "! no dedicated BLUE return via; topology/DC continuity only, NOT a high-frequency return proof.",
        "! Expected: ElmerSolver refuses this template until A1/A3-1..A3-3 are sourced and filled.",
        "Header",
        '  CHECK KEYWORDS "Warn"',
        '  Mesh DB "." "elmer_view_L1"',
        '  Include Path ""',
        '  Results Directory "results"',
        "End",
        "",
        "Simulation",
        "  Coordinate System = Cartesian 2D",
        "  Simulation Type = <REQUIRED_A3_3_SIMULATION_TYPE>",
        "  Steady State Max Iterations = <REQUIRED_A3_4_MAX_ITERATIONS>",
        "  Timestepping Method = <REQUIRED_A3_1_TIMESTEPPING_METHOD>",
        "  Output Intervals = 1",
        '  Post File = "<REQUIRED_A3_4_POST_FILE>"',
        "End",
        "",
        "! PENDING_A1: 3D stackup thickness, Dk/Df,铜厚,阻焊须来自板厂能力原件 + attestation",
        "Body 1",
        "  Target Bodies(1) = 1",
        '  Name = "BLUE near-region viewport L1 (PENDING_A3_3_DOMAIN)"',
        "  Equation = 1",
        "  Material = <REQUIRED_A1_MATERIAL_ID>",
        "End",
        "",
        "Equation 1",
        "  Active Solvers(1) = <REQUIRED_A3_3_ACTIVE_SOLVER_COUNT>",
        "End",
        "",
        "! PENDING_A3-3: 方程与求解器模块须由求解责任人依据 A1/A3 来源值确定",
        "Solver 1",
        "  Equation = <REQUIRED_A3_3_EQUATION>",
        '  Procedure = "<REQUIRED_A3_3_SOLVER_MODULE>" "<REQUIRED_A3_3_SOLVER_ROUTINE>"',
        "  Exec Solver = Always",
        "End",
        "",
        "Material <REQUIRED_A1_MATERIAL_ID>",
        '  Name = "PENDING_A1_BOARD_FAB_ORIGINAL"',
        "  Relative Permittivity = <REQUIRED_A1_DK>",
        "  Dielectric Loss Tangent = <REQUIRED_A1_DF>",
        "  Conductivity = <REQUIRED_A1_COPPER_CONDUCTIVITY>",
        "  Thickness = <REQUIRED_A1_COPPER_THICKNESS>",
        "End",
        "",
        "! PENDING_A3-2 / A3-3: 端口与参考地边界定义须附来源",
        "Boundary Condition 1",
        "  Target Boundaries(1) = <REQUIRED_A3_3_SOURCE_BOUNDARY_ID>",
        '  Name = "<REQUIRED_A3_2_SOURCE_PAD>"',
        "  Voltage = <REQUIRED_A3_1_EXCITATION_V>",
        "  Frequency = <REQUIRED_A3_1_FREQUENCY_HZ>",
        "  Rise Time = <REQUIRED_A3_1_RISE_TIME_S>",
        "End",
        "Boundary Condition 2",
        "  Target Boundaries(1) = <REQUIRED_A3_3_GROUND_BOUNDARY_ID>",
        '  Name = "PENDING_A3_2_REFERENCE_GROUND_DUAL_POUR"',
        "  Ground = <REQUIRED_A3_3_GROUND_FLAG>",
        "End",
        "",
    ]) + "\n"


def validate_sif_text(text, lock):
    """校验模板安全边界：占位符齐全、无猜测物理数值、锁定版本一致。"""
    errors = []
    ph = set(PLACEHOLDER_RE.findall(text))
    required = {
        "<REQUIRED_A1_DK>", "<REQUIRED_A1_DF>", "<REQUIRED_A1_COPPER_THICKNESS>",
        "<REQUIRED_A3_1_EXCITATION_V>", "<REQUIRED_A3_1_FREQUENCY_HZ>",
        "<REQUIRED_A3_1_RISE_TIME_S>", "<REQUIRED_A3_2_SOURCE_PAD>",
        "<REQUIRED_A3_3_EQUATION>", "<REQUIRED_A3_3_SOLVER_MODULE>",
        "<REQUIRED_A3_3_GROUND_BOUNDARY_ID>", "<REQUIRED_A3_4_MAX_ITERATIONS>",
    }
    missing = sorted(required - ph)
    if missing:
        errors.append("missing_placeholders:" + ",".join(missing))
    if FORBIDDEN_PHYSICS_RE.search(text):
        errors.append("forbidden_concrete_physics_value")
    if lock["solver"]["executable_sha256"] not in text:
        errors.append("solver_sha_not_bound_in_template")
    if "NOT EXECUTABLE" not in text:
        errors.append("not_executable_marker_missing")
    return {"ok": not errors, "errors": errors, "placeholder_count": len(ph)}


def build(root=ROOT):
    bindings, errors = validate_bindings(root)
    if errors:
        return {"schema": SCHEMA_MANIFEST, "status": "BINDING_DRIFT_REFUSED", "errors": errors}
    lock = make_a3_4_lock(bindings, root)
    mm = load(Path(root) / Path(MESH_MANIFEST).relative_to(ROOT))
    sif_files = {}
    for level_id in ("coarse", "fine"):
        text = render_sif(level_id, lock, mm)
        vc = validate_sif_text(text, lock)
        if not vc["ok"]:
            errors.extend(f"sif_{level_id}:{e}" for e in vc["errors"])
        sif_files[level_id] = {"path": f"sif/{level_id}/case.sif",
                               "text": text, "placeholder_count": vc["placeholder_count"]}
    return {
        "schema": SCHEMA_MANIFEST,
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "TEMPLATE_READY_NOT_SOLVED" if not errors else "REFUSED",
        "field_solve_executed": False,
        "proven_return_for_blue": False,
        "a3_4_locked": True,
        "a3_4_lock_path": "a3_4_lock.json",
        "a3_4_lock_sha256": None,
        "a1_pending": True,
        "a3_1_to_3_pending": True,
        "sif_files": {k: {"path": v["path"], "sha256": hashlib.sha256(v["text"].encode("utf-8")).hexdigest(),
                          "placeholder_count": v["placeholder_count"]}
                      for k, v in sif_files.items()},
        "bindings": bindings,
        "errors": errors,
        "_texts": {k: v["text"] for k, v in sif_files.items()},
        "_lock": lock,
    }


def refusal_check(sif_path, root=ROOT):
    """在隔离目录真跑 ElmerSolver，实证模板拒解且无结果文件。"""
    with tempfile.TemporaryDirectory() as td:
        work = Path(td) / "case"
        work.mkdir()
        (work / "case.sif").write_bytes(Path(sif_path).read_bytes() if Path(sif_path).is_absolute()
                                        else (Path(root) / sif_path).read_bytes())
        exe = Path(root) / Path(ELMER_SOLVER).relative_to(ROOT)
        try:
            cp = subprocess.run([str(exe), "case.sif"], cwd=work, capture_output=True,
                                text=True, errors="replace", timeout=90)
            rc, out, err = cp.returncode, cp.stdout, cp.stderr
            launched = True
        except Exception as exc:  # noqa: BLE001
            rc, out, err, launched = None, "", str(exc), False
        results = sorted(p.name for p in (work / "results").glob("*")) if (work / "results").is_dir() else []
        excerpt = ((out + "\n" + err).strip().splitlines() or [""])[-6:]
        return {
            "launched": launched,
            "elmer_solver": rel(ELMER_SOLVER),
            "elmer_solver_sha256": EXPECTED_SOLVER_SHA,
            "sif_path": Path(sif_path).name,
            "exit_code": rc,
            "refused": launched and rc not in (0, None) and not results,
            "result_files": results,
            "log_excerpt_tail": excerpt,
            "scope": "隔离临时目录真实调用 ElmerSolver；证明占位模板不可执行、无场量输出",
        }


def self_test():
    cases = []
    built = build()
    ok = not built["errors"] and built["status"] == "TEMPLATE_READY_NOT_SOLVED"
    cases.append({"id": "build_bindings_and_templates_ok", "status": "PASS" if ok else "FAIL",
                  "detail": str(built["errors"])})
    lock = built["_lock"]
    cases.append({"id": "a3_4_locked_solver_and_tolerance", "status": "PASS" if (
        lock["locked"] and lock["solver"]["executable_sha256"] == EXPECTED_SOLVER_SHA
        and lock["solver"]["license"] == "GPL-2.0"
        and all(v == PRESET_TOLERANCE_PCT for v in lock["convergence_tolerance"]["pct"].values())
        and lock["convergence_tolerance"]["owner_confirmed"] is False) else "FAIL"})
    cases.append({"id": "original_skeleton_untouched", "status": "PASS" if (
        lock["original_skeleton_untouched"] and lock["original_skeleton_sha256"] == EXPECTED_SKELETON_SHA
        and lock["original_skeleton_filled_values"] == 0) else "FAIL"})
    cases.append({"id": "two_levels_no_physics_values", "status": "PASS" if (
        set(built["sif_files"]) == {"coarse", "fine"}
        and all(v["placeholder_count"] >= 15 for v in built["sif_files"].values())
        and not built["field_solve_executed"] and not built["proven_return_for_blue"]) else "FAIL"})

    # 正例：锁定记录通过自身校验
    cases.append({"id": "a3_4_lock_validator_accepts", "status": "PASS" if validate_lock(lock)["ok"] else "FAIL",
                  "detail": ",".join(validate_lock(lock)["errors"])})

    # 负例：篡改锁定/绑定与伪造物理值
    def neg(name, cond, detail=""):
        cases.append({"id": "reject_" + name, "status": "PASS" if cond else "FAIL", "detail": detail})

    bad_lock = copy.deepcopy(lock)
    bad_lock["convergence_tolerance"]["pct"]["return_impedance_ohm_pct"] = 0
    neg("zero_tolerance", not validate_lock(bad_lock)["ok"], ",".join(validate_lock(bad_lock)["errors"]))
    bad_lock2 = copy.deepcopy(lock)
    bad_lock2["solver"]["executable_sha256"] = "0" * 64
    neg("unlocked_solver_sha", not validate_lock(bad_lock2)["ok"])
    neg("guessed_dk_value", not validate_sif_text(
        built["_texts"]["coarse"].replace("<REQUIRED_A1_DK>", "4.5"), lock)["ok"])
    neg("missing_a1_placeholder", not validate_sif_text(
        built["_texts"]["coarse"].replace("Relative Permittivity = <REQUIRED_A1_DK>", ""), lock)["ok"])
    neg("missing_a3_placeholder", not validate_sif_text(
        built["_texts"]["fine"].replace("Frequency = <REQUIRED_A3_1_FREQUENCY_HZ>", ""), lock)["ok"])
    neg("unbound_solver_sha_in_sif", not validate_sif_text(
        built["_texts"]["coarse"].replace(EXPECTED_SOLVER_SHA, "0" * 64), lock)["ok"])
    neg("unproven_return_claim", bool(lock["does_not_prove"]) and not built["proven_return_for_blue"])

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for key, rel_p in built["bindings"]["paths"].items():
            src = ROOT / rel_p
            dst = root / rel_p
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(src.read_bytes())
        pcb = root / built["bindings"]["paths"]["pcb"]
        pcb.write_bytes(pcb.read_bytes() + b"TAMPER")
        _, errs = validate_bindings(root)
        neg("tampered_pcb_sha", any("pcb_sha_drift" in e for e in errs), ",".join(errs))
        sif_probe = root / "probe.sif"
        sif_probe.write_text(built["_texts"]["coarse"], encoding="utf-8")
        refusal = refusal_check(sif_probe, root=ROOT)
    cases.append({"id": "elmer_solver_refuses_template", "status": "PASS" if refusal["refused"] else "FAIL",
                  "detail": f"exit={refusal['exit_code']} results={refusal['result_files']}"})
    return {
        "schema": "p1-2-stage-b-sif-probes-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "verdict": "PASS" if all(c["status"] == "PASS" for c in cases) else "FAIL",
        "passed": sum(1 for c in cases if c["status"] == "PASS"),
        "total": len(cases),
        "scope": "只读绑定校验 + 隔离目录真实调用 ElmerSolver；不产生任何场量或真实求解结果",
        "cases": cases,
    }, refusal


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        rep, refusal = self_test()
        (HERE / "sif_template_probes.json").write_text(
            json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (HERE / "sif_refusal_check.json").write_text(
            json.dumps(refusal, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"sif probes: {rep['verdict']} {rep['passed']}/{rep['total']} "
              f"refusal={refusal['refused']} exit={refusal['exit_code']}")
        return 0 if rep["verdict"] == "PASS" and refusal["refused"] else 1
    out = build()
    if out["errors"]:
        print("stage_b_sif REFUSED:", out["errors"])
        return 1
    lock = out.pop("_lock")
    texts = out.pop("_texts")
    (HERE / "a3_4_lock.json").write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lock_sha = sha(HERE / "a3_4_lock.json")
    out["a3_4_lock_sha256"] = lock_sha
    for k, text in texts.items():
        (HERE / out["sif_files"][k]["path"]).write_text(text, encoding="utf-8")
        out["sif_files"][k]["sha256"] = sha(HERE / out["sif_files"][k]["path"])
    (HERE / "sif_template_manifest.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"stage_b_sif: status={out['status']} a3_4_lock={lock_sha[:12]} "
          f"coarse_ph={out['sif_files']['coarse']['placeholder_count']} "
          f"fine_ph={out['sif_files']['fine']['placeholder_count']} errors=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
