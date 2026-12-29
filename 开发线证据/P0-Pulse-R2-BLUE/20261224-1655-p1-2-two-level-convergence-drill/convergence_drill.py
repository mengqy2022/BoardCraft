#!/usr/bin/env python
"""两档收敛对照演练：比较 Steady Current 迭代范数与多次运行耗时。

只读绑定 + 隔离副本真跑 ElmerSolver；不回填正式 .sif 模板、
不调用 validate_solve_result、不写 solve_result.json、不改任何门禁。
结果标 SYNTHETIC_NOT_PHYSICAL / NOT_EVIDENCE。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LEVELS = ("coarse", "fine")
REPEATS = 3
MAX_ITER = 10
MESHES = "runs/P0-Pulse-R2-BLUE/20261223-1625-p1-2-mesh-inputs/meshes"
SIF_DIR = "runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/sif"
WORK = HERE / "work"

BINDINGS = {
    "solver": ".toolchain/elmer/install/bin/ElmerSolver.exe",
    "coarse_header": f"{MESHES}/coarse/elmer_view_L1/mesh.header",
    "fine_header": f"{MESHES}/fine/elmer_view_L1/mesh.header",
    "mesh_manifest": "runs/P0-Pulse-R2-BLUE/20261223-1625-p1-2-mesh-inputs/mesh_inputs_manifest.json",
    "a3_4_lock": "runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/a3_4_lock.json",
    "sif_coarse": f"{SIF_DIR}/coarse/case.sif",
    "sif_fine": f"{SIF_DIR}/fine/case.sif",
    "assumed_inputs": "runs/P0-Pulse-R2-BLUE/20261224-1455-p1-2-assumed-condition-drill/assumed_inputs.json",
    "prior_verdict": "runs/P0-Pulse-R2-BLUE/20261224-1455-p1-2-assumed-condition-drill/verdict.json",
    "stage_abc_gate": "runs/P0-Pulse-R2-BLUE/20261223-1647-p1-2-stage-gate/p1_2_stage_gate.json",
    "a3_b_skeleton": "runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/a3_b_skeleton.json",
    "p1_readiness": "runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/p1_readiness.json",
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
    "assumed_inputs": "d909c934a813540a8ba5521c05779517ecb8ea98b904faa62efff4b24863c869",
    "prior_verdict": "c0b38dc236fd3ca8c7cc4df1a904f4e0a0747aaa79ce89d9aeafc485e0d7f508",
    "stage_abc_gate": "97a05654c49a006f7f5f56b8aa4da4ef0e25cd49acbadabad9e4e1f4b672ac48",
    "a3_b_skeleton": "cbe069e78967dc43334edb3a8f47869d128bfd2e9e497097a013812f2af6ad84",
    "p1_readiness": "37e5c1b3eeb78326172a8fe6c815f0d46a69b5218fc8d8c6942c99d78e4a9930",
    "contract": "b9e1402c6295b564fc2a389de1b5d6e4ffecad3484342f81b58846467bbc4905",
    "preflight": "4ffde6de2acbf7aef26a5e9101b105df8335298c58a6210f29098777de10cc1a",
}

SIF_TEXT = """! P1-2 TWO-LEVEL CONVERGENCE DRILL ONLY - SYNTHETIC_NOT_PHYSICAL - NOT_EVIDENCE
! Linear steady-current drill; iterate cap raised to expose the convergence sequence.
! Not A1 board-fab originals, not A3 sourced values, not a BLUE return field solve.
Check Keywords "Warn"
Header
  Mesh DB "." "elmer_view_L1"
  Results Directory "results"
End
Simulation
  Max Output Level = 5
  Coordinate System = Cartesian 2D
  Simulation Type = Steady
  Steady State Max Iterations = %d
  Output Intervals = 1
  Post File = "convergence_case.vtu"
End
Body 1
  Target Bodies(1) = 2
  Equation = 1
  Material = 1
  Body Force = 1
End
Body Force 1
  Current Source = Real 1000000.0
End
Equation 1
  Active Solvers(1) = 1
End
Solver 1
  Equation = Static Current
  Variable = Potential
  Variable DOFs = 1
  Procedure = "StatCurrentSolve" "StatCurrentSolver"
  Linear System Solver = Direct
  Linear System Direct Method = UMFPack
  Linear System Max Iterations = 500
  Linear System Convergence Tolerance = 1.0e-8
  Steady State Convergence Tolerance = 1.0e-4
End
Material 1
  Name = "ASSUMED_COPPER_SYNTHETIC"
  Electric Conductivity = Real 5.960e+07
End
Boundary Condition 1
  Target Boundaries(1) = 1
  Potential = Real 0.0
End
""" % MAX_ITER

NRM_RE = re.compile(r"ComputeChange: SS \(ITER=(\d+)\) \(NRM,RELC\): \(\s*([0-9.Ee+-]+)\s+([0-9.Ee+-]+)")
TIME_RE = re.compile(r"SOLVER TOTAL TIME\(CPU,REAL\):\s+([0-9.]+)\s+([0-9.]+)")


def sha(p: Path):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def load(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, UnicodeError):
        return {}


def check_bindings(root=ROOT):
    got = {k: sha(Path(root) / v) for k, v in BINDINGS.items()}
    drift = [f"{k}_sha_drift" for k, v in EXPECTED_SHA.items() if got[k] != v]
    return {"ok": not drift and all(got.values()), "actual": got,
            "expected": EXPECTED_SHA, "drift": drift, "paths": BINDINGS}


def check_formal_template_untouched(root=ROOT):
    errors = []
    for level in LEVELS:
        p = Path(root) / f"{SIF_DIR}/{level}/case.sif"
        if not p.is_file():
            errors.append(f"formal_template_missing_{level}")
            continue
        t = p.read_text(encoding="utf-8")
        if len(set(re.findall(r"<REQUIRED_[A-Z0-9_]+>", t))) != 20:
            errors.append(f"formal_template_placeholder_lost_{level}")
        if any(x in t for x in ("ASSUMED_COPPER_SYNTHETIC", "5.960e+07",
                                "Static Current", "StatCurrentSolve", "convergence_case.vtu")):
            errors.append(f"drill_value_leaked_into_formal_template_{level}")
    return errors


def mesh_stats(root, level):
    """从 mesh.header 首行实测节点/单元/边界单元；从清单取网格尺寸。"""
    text = (Path(root) / f"{MESHES}/{level}/elmer_view_L1/mesh.header").read_text(encoding="utf-8")
    m = re.match(r"\s*(\d+)\s+(\d+)\s+(\d+)", text)
    nodes, elements, boundary = (int(x) for x in m.groups()) if m else (0, 0, 0)
    man = load(Path(root) / BINDINGS["mesh_manifest"])
    size = next((x.get("mesh_size_mm") for x in man.get("levels", []) if x.get("id") == level), None)
    return {"mesh_size_mm": size, "nodes": nodes, "elements": elements,
            "boundary_elements": boundary}


def run_once(root, work, exe, timeout=300):
    rdir = work / "results"
    if rdir.exists():
        shutil.rmtree(rdir)
    try:
        cp = subprocess.run([str(exe), "case.sif"], cwd=work, capture_output=True,
                            text=True, errors="replace", timeout=timeout)
        rc, out, err = cp.returncode, cp.stdout, cp.stderr
    except Exception as exc:  # noqa: BLE001
        rc, out, err = None, "", str(exc)
    nrm = [(int(i), float(a), float(b)) for i, a, b in NRM_RE.findall(out)]
    tm = TIME_RE.search(out)
    files = []
    if rdir.is_dir():
        for f in sorted(rdir.iterdir()):
            if f.is_file():
                files.append({"name": f.name, "sha256": sha(f), "bytes": f.stat().st_size})
    return {"exit_code": rc,
            "nrm_series": [x[1] for x in nrm],
            "relc_series": [x[2] for x in nrm],
            "iterations": [x[0] for x in nrm],
            "cpu_s": float(tm.group(1)) if tm else None,
            "real_s": float(tm.group(2)) if tm else None,
            "result_files": files,
            "stdout": out, "stderr": err}


def run_level(root, level, work_root=WORK):
    work = (work_root / level).resolve()
    work.mkdir(parents=True, exist_ok=True)
    mesh_dst = work / "elmer_view_L1"
    if mesh_dst.exists():
        shutil.rmtree(mesh_dst)
    shutil.copytree((Path(root) / MESHES / level / "elmer_view_L1").resolve(), mesh_dst)
    case = work / "case.sif"
    case.write_text(SIF_TEXT, encoding="utf-8")
    exe = Path(root) / BINDINGS["solver"]
    runs = []
    for i in range(REPEATS):
        r = run_once(root, work, exe)
        r["stderr_empty"] = not r["stderr"].strip()
        (work / f"run{i+1}_stdout.log").write_text(r.pop("stdout") or "", encoding="utf-8")
        (work / f"run{i+1}_stderr.log").write_text(r.pop("stderr") or "", encoding="utf-8")
        r["repeat"] = i + 1
        runs.append(r)
    return {"level": level, "case_sha256": sha(case),
            "placeholder_count": len(re.findall(r"<REQUIRED_", SIF_TEXT)),
            "mesh": mesh_stats(root, level), "runs": runs}


def summarize(level_rec):
    runs = level_rec["runs"]
    cpus = [r["cpu_s"] for r in runs if r["cpu_s"] is not None]
    reals = [r["real_s"] for r in runs if r["real_s"] is not None]
    nrm = runs[0]["nrm_series"]
    relc = runs[0]["relc_series"]
    nodes = level_rec["mesh"]["nodes"]
    med_cpu = statistics.median(cpus) if cpus else None
    return {
        "level": level_rec["level"], "mesh": level_rec["mesh"],
        "repeats": len(runs),
        "all_exit0": all(r["exit_code"] == 0 for r in runs),
        "all_have_results": all(bool(r["result_files"]) for r in runs),
        "result_file_bytes": [f["bytes"] for r in runs for f in r["result_files"]],
        "nrm_series": nrm, "relc_series": relc, "iterations": runs[0]["iterations"],
        "nrm_final": nrm[-1] if nrm else None,
        "relc_final": relc[-1] if relc else None,
        "nrm_monotone_nonincreasing": all(b <= a + 1e-12 for a, b in zip(nrm, nrm[1:])),
        "nrm_finite": all(math.isfinite(x) for x in nrm),
        "relc_reaches_zero": any(abs(x) < 1e-12 for x in relc),
        "nrm_identical_across_repeats": all(r["nrm_series"] == nrm for r in runs),
        "cpu_s_samples": cpus, "real_s_samples": reals,
        "cpu_s_median": med_cpu,
        "cpu_s_min": min(cpus) if cpus else None, "cpu_s_max": max(cpus) if cpus else None,
        "real_s_median": statistics.median(reals) if reals else None,
        "cpu_s_per_1k_nodes": (med_cpu * 1000.0 / nodes) if med_cpu and nodes else None,
        "no_stderr_errors": all(r.get("stderr_empty") is True for r in runs),
    }


def compare(a, b):
    """a=coarse, b=fine；只做数值方法层面的比值观察。"""
    if not (a["nrm_final"] and b["nrm_final"] and a["cpu_s_median"] and b["cpu_s_median"]):
        return {"ok": False, "reason": "missing_observation"}
    return {
        "ok": True,
        "nrm_coarse": a["nrm_final"], "nrm_fine": b["nrm_final"],
        "nrm_abs_diff": abs(b["nrm_final"] - a["nrm_final"]),
        "nrm_relative_diff_pct": abs(b["nrm_final"] - a["nrm_final"]) / a["nrm_final"] * 100.0,
        "cpu_median_coarse_s": a["cpu_s_median"], "cpu_median_fine_s": b["cpu_s_median"],
        "cpu_ratio_fine_over_coarse": b["cpu_s_median"] / a["cpu_s_median"],
        "nodes_ratio_fine_over_coarse": b["mesh"]["nodes"] / a["mesh"]["nodes"],
        "elements_ratio_fine_over_coarse": b["mesh"]["elements"] / a["mesh"]["elements"],
        "mesh_size_ratio": a["mesh"]["mesh_size_mm"] / b["mesh"]["mesh_size_mm"],
        "cpu_per_1k_nodes_coarse": a["cpu_s_per_1k_nodes"],
        "cpu_per_1k_nodes_fine": b["cpu_s_per_1k_nodes"],
        "healthy_refinement": (a["all_exit0"] and b["all_exit0"] and a["all_have_results"]
                               and b["all_have_results"] and a["nrm_finite"] and b["nrm_finite"]
                               and a["no_stderr_errors"] and b["no_stderr_errors"]),
    }


def validate_report(rep, root=ROOT):
    errors = list(rep.get("binding_chain", {}).get("drift", []))
    errors += check_formal_template_untouched(root)
    if rep.get("verdict") != "TWO_LEVEL_CONVERGENCE_DRILL_ONLY_NOT_EVIDENCE":
        errors.append("verdict_marker_drift")
    if rep.get("not_evidence") is not True or rep.get("synthetic_not_physical") is not True:
        errors.append("evidence_marker_drift")
    if rep.get("a3_4_convergence_acceptance_performed") is not False:
        errors.append("a3_4_acceptance_claimed")
    if rep.get("validate_solve_result_called") is not False:
        errors.append("solve_result_validator_called")
    if (HERE / "solve_result.json").is_file():
        errors.append("solve_result_written")
    for lv in LEVELS:
        s = (rep.get("summary") or {}).get(lv) or {}
        if s.get("all_exit0") is not True or s.get("all_have_results") is not True:
            errors.append(f"level_not_healthy_{lv}")
        if not s.get("nrm_series") or not s.get("cpu_s_samples"):
            errors.append(f"missing_convergence_or_time_{lv}")
        if s.get("nrm_finite") is not True or s.get("relc_reaches_zero") is not True:
            errors.append(f"convergence_sequence_unhealthy_{lv}")
        if s.get("no_stderr_errors") is not True:
            errors.append(f"stderr_not_empty_{lv}")
        if s.get("repeats") != REPEATS:
            errors.append(f"repeat_count_wrong_{lv}")
    c = rep.get("comparison") or {}
    if c.get("healthy_refinement") is not True:
        errors.append("refinement_not_healthy")
    if c.get("nrm_relative_diff_pct") is None or c.get("cpu_ratio_fine_over_coarse") is None:
        errors.append("missing_comparison_metrics")
    if not rep.get("forbidden_interpretations"):
        errors.append("missing_forbidden_interpretations")
    return errors


def build(root=ROOT, work_root=WORK):
    chain = check_bindings(root)
    errors = list(chain["drift"]) + check_formal_template_untouched(root)
    if errors:
        return {"verdict": "DRILL_REFUSED_BINDINGS", "errors": errors, "binding_chain": chain}
    levels = {lv: run_level(root, lv, work_root) for lv in LEVELS}
    summary = {lv: summarize(levels[lv]) for lv in LEVELS}
    rep = {
        "schema": "p1-2-two-level-convergence-drill-v1",
        "utc": datetime.now(timezone.utc).isoformat(),
        "verdict": "TWO_LEVEL_CONVERGENCE_DRILL_ONLY_NOT_EVIDENCE",
        "synthetic_not_physical": True,
        "not_evidence": True,
        "a3_4_convergence_acceptance_performed": False,
        "validate_solve_result_called": False,
        "user_decision": "用户 2026-12-24 16:51 明示「先做两档收敛对照演练，比较收敛范数和耗时」",
        "purpose": "在假设工况下比较两档网格的 Steady Current 迭代范数序列与多次运行耗时，验证网格加密不炸；不产出 BLUE 回流场量、不做 A3-4 10% 收敛验收",
        "method": {
            "solver": "ElmerSolver 26.2-main (Rev: b9ae2cf)，本地编译",
            "equation": "Static Current / StatCurrentSolver，UMFPack 直接解",
            "steady_state_max_iterations": MAX_ITER,
            "repeats_per_level": REPEATS,
            "time_source": "日志 SOLVER TOTAL TIME(CPU,REAL)，取中位数/min/max，含进程启动与网格加载",
            "nrm_source": "日志 ComputeChange: SS (ITER=...) (NRM,RELC) 的 NRM",
        },
        "binding_chain": chain,
        "levels": levels,
        "summary": summary,
        "comparison": compare(summary["coarse"], summary["fine"]),
        "forbidden_interpretations": [
            "NRM 是 Elmer 数值迭代范数，不是 BLUE 回流阻抗/电流密度/回流路径长度",
            "两档范数差不是 A3-4 锁定的 return_impedance_ohm_pct / peak_current_density_A_per_m2_pct / return_path_length_mm_pct 10% 收敛验收",
            "耗时是本机实测，含启动与网格加载，不是可移植性能基准或成本外推",
            "不得把本演练结果写入 a3_b_skeleton.json、solve_result.json 或总准入",
            "不得据本演练解除生产 HOLD、开启排名或推进 P1-3",
        ],
        "errors": [],
    }
    rep["errors"] = validate_report(rep, root)
    if rep["errors"]:
        rep["verdict"] = "DRILL_REFUSED_POSTCHECK"
    for name, obj in (("verdict.json", rep), ("convergence_comparison.json", {
        "schema": "p1-2-two-level-convergence-comparison-v1",
        "verdict": rep["verdict"], "method": rep["method"],
        "summary": rep["summary"], "comparison": rep["comparison"],
        "forbidden_interpretations": rep["forbidden_interpretations"]})):
        (HERE / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return rep


def self_test():
    cases = []

    def add(name, cond, detail=""):
        cases.append({"name": name, "status": "PASS" if cond else "FAIL", "detail": str(detail)[:180]})

    rep = load(HERE / "verdict.json")
    add("real_verdict_present", rep.get("verdict") == "TWO_LEVEL_CONVERGENCE_DRILL_ONLY_NOT_EVIDENCE")
    add("real_bindings_ok", check_bindings()["ok"])
    add("formal_template_untouched", not check_formal_template_untouched())
    add("no_solve_result_written", not (HERE / "solve_result.json").is_file())
    add("real_no_errors", not validate_report(rep), ",".join(validate_report(rep)))
    add("real_two_levels_healthy", all((rep.get("summary") or {}).get(lv, {}).get("all_exit0") for lv in LEVELS))
    add("real_repeats_3", all((rep.get("summary") or {}).get(lv, {}).get("repeats") == REPEATS for lv in LEVELS))
    add("real_comparison_ok", (rep.get("comparison") or {}).get("healthy_refinement") is True)
    add("real_no_placeholder", all((rep.get("levels") or {}).get(lv, {}).get("placeholder_count") == 0
                                   for lv in LEVELS))

    def neg(name, mutate, expect):
        d = json.loads(json.dumps(rep))
        mutate(d)
        add("reject_" + name, any(expect in e for e in validate_report(d)),
            ",".join(validate_report(d))[:160])

    neg("evidence_flag_flip", lambda d: d.update(not_evidence=False), "evidence_marker_drift")
    neg("synthetic_flag_flip", lambda d: d.update(synthetic_not_physical=False), "evidence_marker_drift")
    neg("a3_4_acceptance_claim", lambda d: d.update(a3_4_convergence_acceptance_performed=True),
        "a3_4_acceptance_claimed")
    neg("validator_called", lambda d: d.update(validate_solve_result_called=True), "solve_result_validator_called")
    neg("verdict_drift", lambda d: d.update(verdict="TWO_LEVEL_CONVERGENCE_ACCEPTED"), "verdict_marker_drift")
    neg("exit_failure", lambda d: d["summary"]["fine"].update(all_exit0=False), "level_not_healthy_fine")
    neg("missing_nrm", lambda d: d["summary"]["fine"].update(nrm_series=[]), "missing_convergence_or_time_fine")
    neg("nonfinite_nrm", lambda d: d["summary"]["fine"].update(nrm_finite=False),
        "convergence_sequence_unhealthy_fine")
    neg("relc_never_zero", lambda d: d["summary"]["coarse"].update(relc_reaches_zero=False),
        "convergence_sequence_unhealthy_coarse")
    neg("stderr_present", lambda d: d["summary"]["fine"].update(no_stderr_errors=False), "stderr_not_empty_fine")
    neg("repeat_count", lambda d: d["summary"]["coarse"].update(repeats=1), "repeat_count_wrong_coarse")
    neg("refinement_unhealthy", lambda d: d["comparison"].update(healthy_refinement=False), "refinement_not_healthy")
    neg("missing_metrics", lambda d: d["comparison"].update(cpu_ratio_fine_over_coarse=None),
        "missing_comparison_metrics")
    neg("missing_forbidden", lambda d: d.update(forbidden_interpretations=[]), "missing_forbidden_interpretations")

    with tempfile.TemporaryDirectory() as td:
        sand = Path(td)
        for rel in BINDINGS.values():
            dst = sand / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / rel, dst)
        add("sandbox_bindings_ok", check_bindings(sand)["ok"])
        (sand / BINDINGS["solver"]).write_bytes((sand / BINDINGS["solver"]).read_bytes() + b"TAMPER")
        add("reject_tampered_solver", "solver_sha_drift" in check_bindings(sand)["drift"])
        (sand / BINDINGS["sif_coarse"]).write_text(
            (ROOT / BINDINGS["sif_coarse"]).read_text(encoding="utf-8").replace(
                "<REQUIRED_A1_DK>", "4.3"), encoding="utf-8")
        add("reject_assumed_value_in_formal_template",
            any("leaked_into_formal" in e or "placeholder_lost" in e
                for e in check_formal_template_untouched(sand)))

    sr = HERE / "solve_result.json"
    sr.write_text("{}", encoding="utf-8")
    try:
        add("reject_solve_result_written", any("solve_result_written" in e for e in validate_report(rep)))
    finally:
        sr.unlink(missing_ok=True)

    passed = sum(1 for c in cases if c["status"] == "PASS")
    out = {"schema": "p1-2-two-level-convergence-probes-v1",
           "scope": "tempdir fixtures + read-only real evidence checks",
           "passed": passed, "total": len(cases),
           "verdict": "PASS" if passed == len(cases) else "FAIL", "cases": cases}
    (HERE / "convergence_probes.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"self-test: {passed}/{len(cases)} {out['verdict']}")
    for c in cases:
        if c["status"] == "FAIL":
            print("  FAIL", c["name"], c["detail"])
    return 0 if passed == len(cases) else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true", help="probes only, no solver run")
    ap.add_argument("--verify-only", action="store_true", help="replay checks on existing report, no solver run")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if args.verify_only:
        rep = load(HERE / "verdict.json")
        errs = validate_report(rep)
        print(f"verify-only: errors={len(errs)}")
        return 0 if not errs else 2
    rep = build()
    print(rep["verdict"])
    for lv in LEVELS:
        s = rep["summary"][lv]
        print(f"  {lv}: nodes={s['mesh']['nodes']} nrm={s['nrm_series']} relc={s['relc_series']} "
              f"cpu_median={s['cpu_s_median']} cpu/1k={s['cpu_s_per_1k_nodes']}")
    c = rep["comparison"]
    print(f"  nrm_rel_diff_pct={c.get('nrm_relative_diff_pct')} cpu_ratio={c.get('cpu_ratio_fine_over_coarse')} "
          f"nodes_ratio={c.get('nodes_ratio_fine_over_coarse')} healthy={c.get('healthy_refinement')}")
    for e in rep.get("errors", []):
        print("  ERROR", e)
    return 0 if not rep.get("errors") else 2


if __name__ == "__main__":
    sys.exit(main())
