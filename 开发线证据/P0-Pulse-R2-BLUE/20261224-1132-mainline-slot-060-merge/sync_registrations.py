"""主线 A/B PCB 改版后的活跃登记同步（字节级、幂等、可审计）。

只把"当前 PCB 文件 SHA"这类绑定字段/活跃基线常量从旧 SHA 换成新 SHA：
  A 参赛版: 0ee4813d... -> ad55990d...
  B 候选26: 0343af42... -> 2e186399...
历史结果 JSON、codex/second-party 包、review 展示页、HANDOFF.md、隔离候选目录、
本轮 merge 目录一律不改，按工作区惯例保留作留证。

用法：
  python -B sync_registrations.py --verify-only
  python -B sync_registrations.py --apply
"""
import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BACKUP = HERE / "backup/registrations"

OLD_A = "0ee4813d49db598498e0b63171718c8f6f0d40623ceb99c38e9a7922b2686f32"
NEW_A = "ad55990d24eb561c070ba0b49fb686650d506806d73abc50fbeeb432243a050f"
OLD_B = "0343af426f904608dfe89237bf2e5e55cf64f45fbb28be10b7ca43bf26b0cf26"
NEW_B = "2e186399c2d2df3456c3bb820daac289cdf39eb3c32e5c9359c0058f2a280ab3"

EV = "contest/BoardCraft/examples/F_Pulse_R2/evidence"
EVC = "contest/BoardCraft/evidence"
STAGE = "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09"
CLOSURE = "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure"

# (相对路径, 旧SHA, 该旧SHA在文件中出现的次数)
A_FILES = [
    (f"{EVC}/quality-gate.json", OLD_A, 1),
    (f"{EVC}/quality-cli.json", OLD_A, 1),
    (f"{EVC}/quality.json", OLD_A, 1),
    (f"{EVC}/electrical-suite.json", OLD_A, 3),
    (f"{EVC}/electrical-suite-cli.json", OLD_A, 1),
    (f"{EVC}/electrical-suite-gate.json", OLD_A, 1),
    (f"{EVC}/electrical-planes/BoardCraft_F_Pulse_R2.json", OLD_A, 1),
    (f"{EV}/cam.json", OLD_A, 1),
    (f"{EV}/copper.json", OLD_A, 1),
    (f"{EV}/gate.json", OLD_A, 1),
    (f"{EV}/geometry.json", OLD_A, 1),
    (f"{EV}/inventory.json", OLD_A, 1),
    (f"{EV}/live-cli.json", OLD_A, 1),
    (f"{EV}/patterns.json", OLD_A, 1),
    (f"{EV}/preflight.json", OLD_A, 2),
    (f"{EV}/project-gate.json", OLD_A, 1),
    (f"{EV}/reopened.json", OLD_A, 1),
    (f"{EV}/rules.json", OLD_A, 1),
    (f"{EV}/stage-final.json", OLD_A, 1),
    ("contest/BoardCraft/handoff/workbuddy-same-project/baseline.json", OLD_A, 1),
    ("contest/BoardCraft/handoff/workbuddy-same-project/control.json", OLD_A, 1),
    (f"{CLOSURE}/preflight_closure.json", OLD_A, 3),
    (f"{CLOSURE}/offline_recheck.json", OLD_A, 2),
]

B_FILES = [
    (f"{STAGE}/PCB_STAGE_FINAL.json", OLD_B, 1),
    (f"{STAGE}/verdict.json", OLD_B, 1),
    (f"{STAGE}/README.md", OLD_B, 1),
    (f"{STAGE}/evidence/engineering-review.json", OLD_B, 1),
    (f"{STAGE}/evidence/equivalence-v2.json", OLD_B, 1),
    (f"{STAGE}/evidence/equivalence.json", OLD_B, 1),
    (f"{STAGE}/evidence/geometry.json", OLD_B, 1),
    (f"{STAGE}/evidence/copper.json", OLD_B, 1),
    (f"{STAGE}/evidence/inventory-export.json", OLD_B, 1),
    (f"{STAGE}/build_v07_v09.py", OLD_B, 1),
    ("engineering/notes/workbuddy-p03/cli-profile.json", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.json", OLD_B, 2),
    ("runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/verdict.json", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/a3_b_skeleton.json", OLD_B, 3),
    ("runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/a3_b_skeleton.py", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/README.md", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261223-1625-p1-2-mesh-inputs/mesh_inputs_manifest.json", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261223-1625-p1-2-mesh-inputs/mesh_input_generator.py", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/stage_c_plan.json", OLD_B, 3),
    ("runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/stage_c_plan.py", OLD_B, 3),
    ("runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/README.md", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/requests/C1_fab_assembly_dfm.md", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/requests/C2_prototype_measurement.md", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261223-1647-p1-2-stage-gate/p1_2_stage_gate.py", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/a3_4_lock.json", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/sif_template_manifest.json", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/stage_b_sif.py", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261223-2207-deferred-to-formal-test/deferred_to_formal_test.json", OLD_B, 2),
    ("runs/P0-Pulse-R2-BLUE/20261223-2207-deferred-to-formal-test/deferred_to_formal_test.py", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261223-2302-p1-2-stage-c-result-runner/result_package.template.json", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261223-2302-p1-2-stage-c-result-runner/stage_c_result_runner.py", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261223-2302-p1-2-stage-c-result-runner/verdict.json", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261223-2335-p1-2-stage-a-input-runner/stage_a_input_runner.py", OLD_B, 1),
    ("runs/P0-Pulse-R2-BLUE/20261222-2350-p1-2-plan/blue_return_baseline.json", OLD_B, 1),
]

TARGETS = A_FILES + B_FILES
NEW_OF = {OLD_A: NEW_A, OLD_B: NEW_B}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--verify-only", action="store_true")
    g.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    report = {"schema": "mainline-slot-060-registration-sync/1",
              "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "mode": "verify-only" if a.verify_only else "apply",
              "old_sha": {"A": OLD_A, "B": OLD_B},
              "new_sha": {"A": NEW_A, "B": NEW_B},
              "files": [], "excluded_as_historical": "history result JSONs, codex/second-party packs, review pages, HANDOFF.md, isolated candidate dir, this merge dir"}

    for rel, old, expect in TARGETS:
        p = ROOT / rel
        assert p.is_file(), f"missing target {rel}"
        raw = p.read_bytes()
        new = NEW_OF[old]
        nold, nnew = raw.count(old.encode()), raw.count(new.encode())
        state = "pending" if nold == expect and nnew == 0 else \
                "already_synced" if nold == 0 and nnew == expect else "unexpected"
        entry = {"path": rel, "side": "A" if old == OLD_A else "B",
                 "old_count": nold, "new_count": nnew, "expected_old_count": expect,
                 "state": state, "sha256_before": sha(raw), "bytes": len(raw)}
        if state == "unexpected":
            raise SystemExit(f"ABORT {rel}: old={nold} new={nnew} expected_old={expect}")
        if a.apply and state == "pending":
            dst = BACKUP / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists():
                shutil.copy2(p, dst)
            assert dst.read_bytes() == raw, f"backup mismatch {rel}"
            out = raw.replace(old.encode(), new.encode())
            assert out.count(old.encode()) == 0 and out.count(new.encode()) == expect
            assert len(out) == len(raw), f"byte length changed {rel}"
            assert b"\r\n" in raw or b"\r\n" not in out, "line endings changed"
            p.write_bytes(out)
            entry["sha256_after"] = sha(out)
            entry["bytes_after"] = len(out)
        report["files"].append(entry)

    pending = [f["path"] for f in report["files"] if f["state"] == "pending"]
    synced = [f["path"] for f in report["files"] if f["state"] == "already_synced"]
    report["summary"] = {"targets": len(TARGETS), "pending_before": len(pending),
                         "already_synced_before": len(synced),
                         "applied_now": len(pending) if a.apply else 0,
                         "A_files": len(A_FILES), "B_files": len(B_FILES)}
    report["verdict"] = "REGISTRATIONS_SYNCED" if a.apply else "VERIFY_ONLY_REGISTRATION_MAP"
    (HERE / "registration_sync.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("targets", len(TARGETS), "pending", len(pending), "already_synced", len(synced),
          "applied", report["summary"]["applied_now"])
    if a.apply:
        p = ROOT / f"{CLOSURE}/preflight_closure.json"
        print("new preflight_closure.json sha256:", sha(p.read_bytes()))
        for rel in (f"{EV}/gate.json", f"{EV}/stage-final.json", f"{STAGE}/PCB_STAGE_FINAL.json",
                    f"{STAGE}/evidence/engineering-review.json", f"{EV}/inventory.json"):
            print("  new", rel, sha((ROOT / rel).read_bytes())[:16])
    print("verdict:", report["verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
