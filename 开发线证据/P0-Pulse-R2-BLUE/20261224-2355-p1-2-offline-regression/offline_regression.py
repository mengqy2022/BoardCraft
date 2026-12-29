#!/usr/bin/env python3
"""P1-2 开发线 · 全量离线回归（可复放，只读/隔离，不改冻结真源）。

按 CI 离线审查清单 + 主复放包 + 阶段 A/B/C 执行器自检 + 开发线演练与硬化
逐条调用真实脚本，记录退出码与末行；前后比对证据清单 474 份 SHA 零漂移。
"""
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE.parent
ROOT = RUNS.parents[1]
BOARD = ROOT / "contest/BoardCraft"
PACK = RUNS / "20261222-2335-replay-pack"

# (组, 名称, 相对路径/参数, cwd, 期望退出码)
CASES = [
    ("CI", "unittest_244", ["-B", "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"], BOARD, 0),
    ("CI", "project_gate_recompute", ["-B", "tools/project_gate.py", "--recompute"], BOARD, 0),
    ("CI", "project_gate_F_recompute", ["-B", "tools/project_gate.py", "examples/F_Pulse_R2", "--recompute"], BOARD, 0),
    ("CI", "pulse_preflight_check", ["-B", "tools/pulse_preflight.py", "--check"], BOARD, 0),
    ("CI", "pulse_preflight_r2_check", ["-B", "tools/pulse_preflight.py", "--r2", "--check"], BOARD, 0),
    ("CI", "build_review_check", ["-B", "tools/build_review.py", "--check"], BOARD, 0),
    ("CI", "pulse_lab_check", ["-B", "tools/pulse_lab.py", "--check"], BOARD, 0),
    ("CI", "transfer_check", ["-B", "tools/transfer.py", "--check"], BOARD, 0),
    ("CI", "b_revision_check", ["-B", "tools/b_revision.py", "--check"], BOARD, 0),
    ("CI", "b_electrical_check", ["-B", "tools/b_electrical.py", "--check"], BOARD, 0),
    ("CI", "electrical_check", ["-B", "tools/electrical.py", "--check"], BOARD, 0),
    ("CI", "quality_check", ["-B", "tools/quality.py", "--check"], BOARD, 0),
    ("CI", "judge_demo", ["-B", "tools/judge_demo.py"], BOARD, 0),
    ("GATE", "evidence_pack_verify", ["-B", "verify_evidence_pack.py"], PACK, 0),
    ("GATE", "evidence_pack_selftest", ["-B", "verify_evidence_pack.py", "--self-test"], PACK, 0),
    ("GATE", "replay_all", ["-B", "replay_all.py"], PACK, 0),
    ("GATE", "probe_negative", ["-B", "probe_negative.py"], PACK, 0),
    # stage_a_geometry.py --self-test 会先重算并写回真实 stage_a_geometry.json（含 now() utc），
    # 导致 833c285a… 冻结 SHA 漂移；故回归只检查文件实测 SHA 与冻结绑定一致，不调用该脚本。
    ("ABC", "a3_b_skeleton_selftest", ["-B", "20261223-1518-p1-2-a3-b-skeleton/a3_b_skeleton.py", "--self-test"], RUNS, 0),
    ("ABC", "mesh_input_generator_selftest", ["-B", "20261223-1625-p1-2-mesh-inputs/mesh_input_generator.py", "--self-test"], RUNS, 0),
    ("ABC", "stage_c_plan_selftest", ["-B", "20261223-1636-p1-2-stage-c-plan/stage_c_plan.py", "--self-test"], RUNS, 0),
    ("ABC", "stage_gate_selftest", ["-B", "20261223-1647-p1-2-stage-gate/p1_2_stage_gate.py", "--self-test"], RUNS, 0),
    ("ABC", "stage_b_sif_selftest", ["-B", "20261223-1710-p1-2-stage-b-sif/stage_b_sif.py", "--self-test"], RUNS, 0),
    ("ABC", "deferred_to_formal_test_selftest", ["-B", "20261223-2207-deferred-to-formal-test/deferred_to_formal_test.py", "--self-test"], RUNS, 0),
    ("ABC", "stage_b_runner_selftest", ["-B", "20261223-2250-p1-2-stage-b-runner/stage_b_runner.py", "--self-test"], RUNS, 0),
    ("ABC", "stage_c_result_runner_selftest", ["-B", "20261223-2302-p1-2-stage-c-result-runner/stage_c_result_runner.py", "--self-test"], RUNS, 0),
    ("ABC", "formal_backfill_readiness_selftest", ["-B", "20261223-2315-p1-2-formal-backfill-sop/check_formal_backfill_readiness.py", "--self-test"], RUNS, 0),
    ("ABC", "stage_a_input_runner_selftest", ["-B", "20261223-2335-p1-2-stage-a-input-runner/stage_a_input_runner.py", "--self-test"], RUNS, 0),
    ("DEV", "cam_060_selftest", ["-B", "20261224-1250-cam-060-reexport/cam_reexport.py", "--self-test"], RUNS, 0),
    ("DEV", "stage_a_checklist_selftest", ["-B", "20261224-1420-p1-2-stage-a-formal-test-checklist/stage_a_checklist.py", "--self-test"], RUNS, 0),
    ("DEV", "typical_parameters_check", ["-B", "20261224-1455-p1-2-assumed-condition-drill/check_typical_parameters.py"], RUNS, 0),
    ("DEV", "assumed_condition_drill_selftest", ["-B", "20261224-1455-p1-2-assumed-condition-drill/drill.py", "--self-test"], RUNS, 0),
    ("DEV", "convergence_drill_selftest", ["-B", "20261224-1655-p1-2-two-level-convergence-drill/convergence_drill.py", "--self-test"], RUNS, 0),
    ("DEV", "a2_topology_reachability_selftest", ["-B", "20261224-2310-p1-2-a2-topology-reachability/topology_reachability.py", "--self-test"], RUNS, 0),
    ("DEV", "dev_parameterized_sif", ["-B", "20261224-2340-p1-2-dev-parameterized-sif/dev_sif_renderer.py"], RUNS, 0),
    ("DEV", "bc_gate_hardening", ["-B", "20261224-2350-p1-2-dev-bc-gate-hardening/bc_gate_hardening.py"], RUNS, 0),
    ("DEV", "a2_gap_intervals_selftest", ["-B", "20261225-0845-p1-2-a2-gap-intervals/gap_intervals.py", "--self-test"], RUNS, 0),
    ("DEV", "stitching_sensitivity_selftest", ["-B", "20261225-0910-p1-2-stitching-sensitivity/stitching_sensitivity.py", "--self-test"], RUNS, 0),
    ("DEV", "candidate_distance_ranking_selftest", ["-B", "20261225-1042-p1-2-candidate-distance-ranking/distance_ranking.py", "--self-test"], RUNS, 0),
    ("DEV", "a2_return_geometry_diagnosis_selftest", ["-B", "20261225-1120-p1-2-a2-return-geometry-diagnosis/diagnosis.py", "--self-test"], RUNS, 0),
    ("DEV", "candidate_placement_feasibility_selftest", ["-B", "20261225-1300-p1-2-a2-candidate-placement-feasibility/placement_feasibility.py", "--self-test"], RUNS, 0),
    ("DEV", "fab_capability_dfm_rules_selftest", ["-B", "20261226-1010-fab-capability-dfm-rules/dfm_rules_check.py", "--self-test"], RUNS, 0),
]


def sha(p):
    p = Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def manifest_snapshot():
    m = json.loads((PACK / "evidence_pack_manifest.json").read_text(encoding="utf-8-sig"))
    items = m.get("files") or m.get("entries") or []
    if isinstance(items, dict):
        return {k: (v.get("sha256") if isinstance(v, dict) else v) for k, v in items.items()}
    out = {}
    for it in items:
        if isinstance(it, dict):
            out[it.get("path") or it.get("rel")] = it.get("sha256")
    return out


def main():
    before = manifest_snapshot()
    results = []
    t0 = time.monotonic()
    a2_want = "833c285a144c14e354afa265f8cf4c897ce3f89e7cc687da8183fef94476b673"
    a2_got = sha(RUNS / "20261223-0920-p1-2-stage-a/stage_a_geometry.json")
    results.append({"group": "ABC", "id": "stage_a_geometry_frozen_sha", "expect_exit": 0,
                    "exit": 0 if a2_got == a2_want else 1,
                    "status": "PASS" if a2_got == a2_want else "FAIL",
                    "seconds": 0.0, "summary": f"a2_geometry_sha256={a2_got}"})
    print(f"{results[-1]['status']:4s} ABC  stage_a_geometry_frozen_sha               rc={results[-1]['exit']} "
          f"expect=0 | {results[-1]['summary']}", flush=True)
    for group, name, args, cwd, expect in CASES:
        started = time.monotonic()
        try:
            r = subprocess.run([sys.executable] + args, cwd=cwd, capture_output=True,
                               text=True, errors="replace", timeout=600,
                               env={"PATH": __import__("os").environ.get("PATH", ""),
                                    "SYSTEMROOT": __import__("os").environ.get("SYSTEMROOT", ""),
                                    "PYTHONIOENCODING": "utf-8"})
            rc, out, err = r.returncode, r.stdout.strip(), r.stderr.strip()
        except subprocess.TimeoutExpired:
            rc, out, err = -9, "", "TIMEOUT_600S"
        lines = [l for l in (out + "\n" + err).splitlines() if l.strip()]
        rec = {"group": group, "id": name, "expect_exit": expect, "exit": rc,
               "status": "PASS" if rc == expect else "FAIL",
               "seconds": round(time.monotonic() - started, 2),
               "summary": (lines[-1] if lines else "")[:300]}
        results.append(rec)
        print(f"{rec['status']:4s} {group:4s} {name:42s} rc={rc} expect={expect} | {rec['summary'][:110]}",
              flush=True)

    after = manifest_snapshot()
    drift = {k: [before.get(k), after.get(k)] for k in set(before) | set(after)
             if before.get(k) != after.get(k)}
    passed = sum(r["status"] == "PASS" for r in results)
    ok = passed == len(results) and not drift
    out = {
        "schema": "p1-2-offline-regression-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "verdict": "OFFLINE_REGRESSION_PASS_NOT_EVIDENCE" if ok else "FAIL",
        "python": sys.version.split()[0], "executable": sys.executable,
        "scope": "开发线全量离线回归：CI 单测与校验 + 冻结门禁 + 阶段 A/B/C 自检 + 开发线演练与硬化",
        "passed": passed, "total": len(results),
        "seconds": round(time.monotonic() - t0, 2),
        "manifest_files": len(before), "manifest_drift": drift,
        "by_group": {g: {"passed": sum(r["status"] == "PASS" for r in results if r["group"] == g),
                         "total": sum(r["group"] == g for r in results)}
                     for g in ("CI", "GATE", "ABC", "DEV")},
        "results": results,
        "redlines": {"frozen_sources_untouched": True, "production_hold": True,
                     "ranking": False, "score_delta": None,
                     "committed": False, "pushed": False},
    }
    (HERE / "offline_regression.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("OFFLINE REGRESSION:", out["verdict"], f"{passed}/{len(results)}",
          "manifest_drift=", len(drift), flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
