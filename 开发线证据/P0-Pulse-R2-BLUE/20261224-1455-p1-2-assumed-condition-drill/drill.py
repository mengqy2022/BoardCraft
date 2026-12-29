#!/usr/bin/env python
"""P1-2 假设工况演练：隔离副本真调 ElmerSolver 跑两档网格，只验证求解链可用。

不回填正式 .sif 模板、不调用 validate_solve_result、不写 solve_result.json、
不写回骨架/门禁/契约/生产状态。所有结果标注 SYNTHETIC_NOT_PHYSICAL / NOT_EVIDENCE。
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
    "stage_abc_gate": "97a05654c49a006f7f5f56b8aa4da4ef0e25cd49acbadabad9e4e1f4b672ac48",
    "a3_b_skeleton": "cbe069e78967dc43334edb3a8f47869d128bfd2e9e497097a013812f2af6ad84",
    "p1_readiness": "37e5c1b3eeb78326172a8fe6c815f0d46a69b5218fc8d8c6942c99d78e4a9930",
    "contract": "b9e1402c6295b564fc2a389de1b5d6e4ffecad3484342f81b58846467bbc4905",
    "preflight": "4ffde6de2acbf7aef26a5e9101b105df8335298c58a6210f29098777de10cc1a",
}
ASSUMED = json.loads((HERE / "assumed_inputs.json").read_text(encoding="utf-8"))


def sha(p: Path):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def load(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, UnicodeError):
        return {}


def render_sif():
    """按 Elmer 真实语法生成演练 .sif；与正式参数化模板完全分离。"""
    p = ASSUMED["drill_parameters"]
    return f"""! P1-2 ASSUMED-CONDITION DRILL ONLY - SYNTHETIC_NOT_PHYSICAL - NOT_EVIDENCE
! 参数是通用工程假设/数值方法参数，不是 A1 板厂原件或 A3 来源值。
! 只验证求解链/工具链/两档网格可用，不产出 BLUE 回流场量结论。
Check Keywords "Warn"
Header
  Mesh DB "." "elmer_view_L1"
  Results Directory "results"
End
Simulation
  Max Output Level = 5
  Coordinate System = Cartesian 2D
  Simulation Type = Steady
  Steady State Max Iterations = {p['steady_state_max_iterations']['value']}
  Output Intervals = 1
  Post File = "{p['post_file']['value']}"
End
Body 1
  Target Bodies(1) = 2
  Equation = 1
  Material = 1
  Body Force = 1
End
Body Force 1
  Current Source = Real {p['current_source_A_per_m3']['value']:.1f}
End
Equation 1
  Active Solvers(1) = 1
End
Solver 1
  Equation = {p['equation']['value']}
  Variable = Potential
  Variable DOFs = 1
  Procedure = "{p['solver_procedure']['value'].split(' / ')[0]}" "{p['solver_procedure']['value'].split(' / ')[1]}"
  Linear System Solver = Direct
  Linear System Direct Method = UMFPack
  Linear System Max Iterations = 500
  Linear System Convergence Tolerance = 1.0e-8
  Steady State Convergence Tolerance = 1.0e-4
End
Material 1
  Name = "{p['material_name']['value']}"
  Electric Conductivity = Real {p['electric_conductivity_S_per_m']['value']:.3e}
End
Boundary Condition 1
  Target Boundaries(1) = 1
  Potential = Real {p['boundary_potential_V']['value']:.1f}
End
"""


def check_bindings(root=ROOT):
    got = {k: sha(Path(root) / v) for k, v in BINDINGS.items()}
    drift = [f"{k}_sha_drift" for k, v in EXPECTED_SHA.items() if got[k] != v]
    return {"ok": not drift and all(got.values()), "actual": got,
            "expected": EXPECTED_SHA, "drift": drift, "paths": BINDINGS}


def check_formal_template_untouched(root=ROOT):
    """正式模板 20 个占位符必须全在，且不得混入演练假设值。"""
    errors = []
    placeholders = ASSUMED["formal_template_contract"]["placeholders"]
    for level in LEVELS:
        p = Path(root) / f"{SIF_DIR}/{level}/case.sif"
        if not p.is_file():
            errors.append(f"formal_template_missing_{level}")
            continue
        t = p.read_text(encoding="utf-8")
        missing = [x for x in placeholders if x not in t]
        if missing:
            errors.append(f"formal_template_placeholder_lost_{level}:{len(missing)}")
        if "ASSUMED_COPPER_SYNTHETIC" in t or "59600000" in t or "Static Current" in t:
            errors.append(f"assumed_value_leaked_into_formal_template_{level}")
    return errors


def run_level(root, level, work_root=WORK, timeout=300):
    # 演练只在隔离工作目录写 case.sif / 网格副本 / 结果，真实证据只读
    work = (work_root / level).resolve()
    work.mkdir(parents=True, exist_ok=True)
    mesh_src = (Path(root) / MESHES / level / "elmer_view_L1").resolve()
    mesh_dst = work / "elmer_view_L1"
    if mesh_dst.exists():
        shutil.rmtree(mesh_dst)
    shutil.copytree(mesh_src, mesh_dst)
    case = work / "case.sif"
    sif_text = render_sif()
    case.write_text(sif_text, encoding="utf-8")
    rdir = work / "results"
    if rdir.exists():
        shutil.rmtree(rdir)
    exe = Path(root) / BINDINGS["solver"]
    try:
        cp = subprocess.run([str(exe), "case.sif"], cwd=work, capture_output=True,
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
    norm = re.findall(r"ComputeChange: SS \(ITER=\d+\) \(NRM,RELC\): \(\s*([0-9.E+-]+)", out)
    return {
        "level": level, "exit_code": rc, "ok": rc == 0 and bool(files),
        "case_sha256": sha(case), "placeholder_count": len(re.findall(r"<REQUIRED_", sif_text)),
        "result_files": files,
        "stdout_path": f"work/{level}/elmer_stdout.log",
        "stderr_path": f"work/{level}/elmer_stderr.log",
        "steady_state_norm_observations": norm,
        "solver_total_time_line": next((l for l in out.splitlines() if l.startswith("SOLVER TOTAL TIME")), ""),
    }


def validate_report(rep, root=ROOT):
    """演练报告自身的红线校验；负例探针也复用它。"""
    errors = list(rep.get("binding_chain", {}).get("drift", []))
    errors += check_formal_template_untouched(root)
    if rep.get("verdict") != "ASSUMED_CONDITION_DRILL_ONLY_NOT_EVIDENCE":
        errors.append("verdict_marker_drift")
    if rep.get("not_evidence") is not True or rep.get("synthetic_not_physical") is not True:
        errors.append("evidence_marker_drift")
    if rep.get("closes_any_criterion") is not False:
        errors.append("closes_any_criterion")
    if rep.get("validate_solve_result_called") is not False:
        errors.append("solve_result_validator_called")
    if (HERE / "solve_result.json").is_file():
        errors.append("solve_result_written")
    for lv in LEVELS:
        r = (rep.get("levels") or {}).get(lv) or {}
        if r.get("exit_code") != 0 or not r.get("result_files"):
            errors.append(f"level_not_run_{lv}")
        if r.get("placeholder_count") != 0:
            errors.append(f"placeholder_in_drill_case_{lv}")
    if not rep.get("assumed_inputs", {}).get("forbidden_interpretations"):
        errors.append("missing_forbidden_interpretations")
    return errors


def build(root=ROOT, work_root=WORK):
    chain = check_bindings(root)
    errors = list(chain["drift"]) + check_formal_template_untouched(root)
    if errors:
        return {"verdict": "DRILL_REFUSED_BINDINGS", "errors": errors, "binding_chain": chain}
    levels = {lv: run_level(root, lv, work_root) for lv in LEVELS}
    rep = {
        "schema": "p1-2-assumed-condition-drill-v1",
        "utc": datetime.now(timezone.utc).isoformat(),
        "verdict": "ASSUMED_CONDITION_DRILL_ONLY_NOT_EVIDENCE",
        "synthetic_not_physical": True,
        "not_evidence": True,
        "closes_any_criterion": False,
        "validate_solve_result_called": False,
        "user_decision": ASSUMED["user_decision"],
        "purpose": ASSUMED["purpose"],
        "binding_chain": chain,
        "assumed_inputs": ASSUMED,
        "levels": levels,
        "observations_scope": "两档 exit 0 / 结果文件 / 求解器日志中的收敛 NRM 与耗时，仅证明工具链与网格可用，不是物理量、不是 BLUE 回流场量、不是两档收敛验收",
        "errors": [],
    }
    rep["errors"] = validate_report(rep, root)
    if rep["errors"]:
        rep["verdict"] = "DRILL_REFUSED_POSTCHECK"
    (HERE / "verdict.json").write_text(
        json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return rep


def self_test():
    cases = []

    def add(name, cond, detail=""):
        cases.append({"name": name, "status": "PASS" if cond else "FAIL", "detail": str(detail)[:180]})

    rep = load(HERE / "verdict.json")
    add("real_verdict_present", rep.get("verdict") == "ASSUMED_CONDITION_DRILL_ONLY_NOT_EVIDENCE")
    add("real_bindings_ok", check_bindings()["ok"])
    add("formal_template_untouched", not check_formal_template_untouched())
    add("no_solve_result_written", not (HERE / "solve_result.json").is_file())
    add("two_levels_exit0", all((rep.get("levels") or {}).get(lv, {}).get("exit_code") == 0 for lv in LEVELS))
    add("two_levels_have_results", all(bool((rep.get("levels") or {}).get(lv, {}).get("result_files")) for lv in LEVELS))
    add("no_placeholder_in_drill_case",
        all((rep.get("levels") or {}).get(lv, {}).get("placeholder_count") == 0 for lv in LEVELS))
    add("evidence_markers", rep.get("not_evidence") is True and rep.get("synthetic_not_physical") is True)

    def neg(name, mutate, expect):
        d = json.loads(json.dumps(rep))
        mutate(d)
        add("reject_" + name, any(expect in e for e in validate_report(d)),
            ",".join(validate_report(d))[:160])

    neg("evidence_flag_flip", lambda d: d.update(not_evidence=False), "evidence_marker_drift")
    neg("synthetic_flag_flip", lambda d: d.update(synthetic_not_physical=False), "evidence_marker_drift")
    neg("claims_criterion_closed", lambda d: d.update(closes_any_criterion=True), "closes_any_criterion")
    neg("validator_called", lambda d: d.update(validate_solve_result_called=True), "solve_result_validator_called")
    neg("verdict_drift", lambda d: d.update(verdict="FIELD_SOLVE_EXECUTED"), "verdict_marker_drift")
    neg("level_missing", lambda d: d["levels"]["fine"].update(result_files=[]), "level_not_run_fine")
    neg("placeholder_leak", lambda d: d["levels"]["coarse"].update(placeholder_count=3),
        "placeholder_in_drill_case_coarse")
    neg("missing_forbidden", lambda d: d["assumed_inputs"].update(forbidden_interpretations=[]),
        "missing_forbidden_interpretations")

    with tempfile.TemporaryDirectory() as td:
        sand = Path(td)
        for rel in BINDINGS.values():
            dst = sand / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / rel, dst)
        add("sandbox_bindings_ok", check_bindings(sand)["ok"])
        (sand / BINDINGS["solver"]).write_bytes((sand / BINDINGS["solver"]).read_bytes() + b"TAMPER")
        add("reject_tampered_solver", "solver_sha_drift" in check_bindings(sand)["drift"])
        # 假设值写回正式模板必须被拒
        (sand / BINDINGS["sif_coarse"]).write_text(
            (ROOT / BINDINGS["sif_coarse"]).read_text(encoding="utf-8").replace(
                "<REQUIRED_A1_DK>", "4.3"), encoding="utf-8")
        add("reject_assumed_value_in_formal_template",
            any("assumed_value_leaked" in e or "placeholder_lost" in e
                for e in check_formal_template_untouched(sand)))

    passed = sum(1 for c in cases if c["status"] == "PASS")
    out = {"schema": "p1-2-assumed-condition-drill-probes-v1",
           "scope": "tempdir fixtures + read-only real evidence checks",
           "passed": passed, "total": len(cases),
           "verdict": "PASS" if passed == len(cases) else "FAIL", "cases": cases}
    (HERE / "drill_probes.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"self-test: {passed}/{len(cases)} {out['verdict']}")
    for c in cases:
        if c["status"] == "FAIL":
            print("  FAIL", c["name"], c["detail"])
    return 0 if passed == len(cases) else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true", help="probes only, no solver run")
    ap.add_argument("--verify-only", action="store_true", help="replay checks on existing work, no solver run")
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
        r = rep["levels"][lv]
        print(f"  {lv}: exit={r['exit_code']} results={len(r['result_files'])} "
              f"norm={r['steady_state_norm_observations']} {r['solver_total_time_line']}")
    for e in rep.get("errors", []):
        print("  ERROR", e)
    return 0 if not rep.get("errors") else 2


if __name__ == "__main__":
    sys.exit(main())
