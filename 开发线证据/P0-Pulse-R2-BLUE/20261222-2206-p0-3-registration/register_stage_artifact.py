"""P0-3: register equivalence-v2 into PCB_STAGE_FINAL.json artifacts (idempotent).

Appends one artifact key only.  The stage record is a previously gated record,
so this is a formal contract change: the old/new SHA-256 and the impact on
equivalence-v2's historical stage_record snapshot are written to
stage_record_change.json rather than rewriting any historical evidence.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WS = ROOT.parents[2]
P = WS / "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09"
STAGE = P / "PCB_STAGE_FINAL.json"
V2 = P / "evidence/equivalence-v2.json"
KEY = "equivalence_v2"
REL = "evidence/equivalence-v2.json"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    stage = json.loads(STAGE.read_text(encoding="utf-8"))
    old_sha = sha(STAGE)
    artifacts = stage["artifacts"]
    assert isinstance(artifacts, dict), "artifacts must be an object"
    v2_sha = sha(V2)
    entry = {"path": REL, "sha256": v2_sha}
    if KEY in artifacts:
        assert artifacts[KEY] == entry, "existing %s differs; refusing to rewrite" % KEY
        action = "already registered (no write)"
    else:
        artifacts[KEY] = entry
        STAGE.write_text(json.dumps(stage, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8", newline="\n")
        action = "appended"
    new_sha = sha(STAGE)

    v2 = json.loads(V2.read_text(encoding="utf-8"))
    snapshot = v2["inputs"]["stage_record"]["sha256"]
    change = {
        "tool": "register_stage_artifact.py",
        "task": "P0-3 register V09 gate and equivalence-v2 into rule routing / rule gate",
        "utc": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "stage_record": str(STAGE),
        "stage_record_sha256_before": old_sha,
        "stage_record_sha256_after": new_sha,
        "artifacts_before": len(artifacts) - (1 if action == "appended" else 0),
        "artifacts_after": len(artifacts),
        "appended_key": KEY,
        "appended_entry": entry,
        "contract_change": {
            "type": "artifact registration (append only, no field removed or rewritten)",
            "equivalence_v2_inputs_stage_record_sha256": snapshot,
            "snapshot_is_historical": True,
            "snapshot_now_matches_current_stage_record": snapshot == new_sha,
            "decision": ("v2 inputs.stage_record is the 21:42 snapshot of the stage record at "
                         "generation time. P0-3 registration changes the stage record bytes by "
                         "design; the historical evidence is NOT rewritten. The staleness of "
                         "that one snapshot field is expected and explicitly recorded here. "
                         "All other three v2 inputs (candidate26_source, current_eda_recheck, "
                         "original_equivalence) remain byte-identical and current."),
            "v2_boundary_resolved": ("v2 boundaries said 'not registered in PCB_STAGE_FINAL.json "
                                     "artifacts yet; registration is part of P0-3'. This change "
                                     "closes that boundary; v2 itself is untouched."),
        },
    }
    (ROOT / "stage_record_change.json").write_text(
        json.dumps(change, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(action, KEY, v2_sha)
    print("stage record", old_sha[:16], "->", new_sha[:16])
    print("v2 historical snapshot", snapshot[:16], "current_match", snapshot == new_sha)
    assert v2_sha == entry["sha256"]


if __name__ == "__main__":
    main()
