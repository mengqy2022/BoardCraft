"""Negative probes for tools/check_v09_review.py against the real evidence package.

Each case mutates exactly one field in memory (archived files are never touched)
and must be BLOCKED by the gate with the expected error marker. Two positive
controls prove the harness does not reject everything.
"""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WS = ROOT.parents[2]
TOOLS = WS / "contest/BoardCraft/tools"
sys.path.insert(0, str(TOOLS))
import check_v09_review as gate  # noqa: E402

P = WS / "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09"
REVIEW = P / "evidence/engineering-review.json"
STAGE = P / "PCB_STAGE_FINAL.json"
base_review = gate.load_json(REVIEW)
base_stage = gate.load_json(STAGE)


def mutated_review(fn):
    obj = copy.deepcopy(base_review)
    fn(obj)
    return obj


def mutated_stage(fn):
    obj = copy.deepcopy(base_stage)
    fn(obj)
    return obj


CASES = [
    ("missing_category", "categories must be exactly",
     lambda: mutated_review(lambda d: d["categories"].pop("FAB")), None),
    ("missing_required_field", "missing or empty margin",
     lambda: mutated_review(lambda d: d["categories"]["PI"].pop("margin")), None),
    ("empty_open_items", "open_items must not be empty",
     lambda: mutated_review(lambda d: d["categories"]["FAB"].__setitem__("open_items", [])), None),
    ("unknown_evidence_key", "unresolvable evidence key",
     lambda: mutated_review(lambda d: d["categories"]["SI"]["evidence"].append("ghost_artifact")), None),
    ("duplicate_evidence_key", "duplicate entries in evidence",
     lambda: mutated_review(lambda d: d["categories"]["FAB"]["evidence"].append("gbl")), None),
    ("numeric_tamper_BLUE", "numeric claim BLUE",
     lambda: mutated_review(lambda d: d["categories"]["SI"].__setitem__(
         "result", d["categories"]["SI"]["result"].replace("14.142 mm", "14.999 mm"))), None),
    ("numeric_tamper_FAB_tool_gap", "numeric claim min_tool_gap",
     lambda: mutated_review(lambda d: d["categories"]["FAB"].__setitem__(
         "result", d["categories"]["FAB"]["result"].replace("0.7797 mm", "0.9999 mm"))), None),
    ("false_pass_claim", "forbidden false-pass claim",
     lambda: mutated_review(lambda d: d["categories"]["THERMAL"].__setitem__(
         "result", d["categories"]["THERMAL"]["result"] + "；温升实测通过")), None),
    ("thermal_estimate_removed", "must state the result is a design estimate",
     lambda: mutated_review(lambda d: (d["categories"]["THERMAL"].__setitem__(
         "result", d["categories"]["THERMAL"]["result"].replace("估算", "复算")),
         d["categories"]["THERMAL"].__setitem__(
             "margin", d["categories"]["THERMAL"]["margin"].replace("估算", "复算")))), None),
    ("scope_without_disclaimer", "scope must disclaim",
     lambda: mutated_review(lambda d: d.__setitem__("scope", "全部验证通过")), None),
    ("schema_mismatch", "schema must be",
     lambda: mutated_review(lambda d: d.__setitem__("schema", "pcb-v09-six-categories-v0")), None),
    ("checks_key_removed", "coverage mismatch",
     lambda: mutated_review(lambda d: d["categories"]["FAB"].__setitem__("checks_keys", [])), None),
    ("na_without_classification_basis", "not_applicable without classification basis evidence",
     None, lambda: mutated_stage(lambda d: d["checks"]["PCB-L18"].__setitem__("evidence", ["pcb"]))),
    ("check_not_passed", "is not passed",
     None, lambda: mutated_stage(lambda d: d["checks"]["PI"].__setitem__("status", "not_checked"))),
    ("stale_artifact_sha", "missing or stale SHA-256",
     None, lambda: mutated_stage(lambda d: d["artifacts"]["copper"].__setitem__("sha256", "0" * 64))),
]

results = []
print("baseline:", gate.validate(REVIEW, STAGE))
assert gate.validate(REVIEW, STAGE) == [], "baseline must PASS"

# positive controls: an untouched in-memory copy and a harmless whitespace edit
controls = [
    ("control_untouched_deepcopy", lambda: copy.deepcopy(base_review), None),
    ("control_non_numeric_text_edit", lambda: mutated_review(
        lambda d: d["categories"]["EMC"].__setitem__("basis", d["categories"]["EMC"]["basis"] + "；附加说明")), None),
]
for name, mk_review, mk_stage in controls:
    r = gate.validate(REVIEW, STAGE, review=mk_review() if mk_review else None,
                      stage=mk_stage() if mk_stage else None)
    ok = r == []
    print("CONTROL", "OK  " if ok else "FAIL", name, r)
    results.append({"case": name, "category": "positive_control", "expected": "PASS",
                    "passed": ok, "errors": r})
    assert ok, "positive control unexpectedly blocked: " + name

for name, marker, mk_review, mk_stage in CASES:
    r = gate.validate(REVIEW, STAGE, review=mk_review() if mk_review else None,
                      stage=mk_stage() if mk_stage else None)
    ok = bool(r) and any(marker in e for e in r)
    print("PROBE ", "OK  " if ok else "FAIL", name, "|", "; ".join(r)[:220])
    results.append({"case": name, "category": "negative_probe", "expected_marker": marker,
                    "blocked": bool(r), "passed": ok, "errors": r})
    assert ok, "negative probe not rejected as expected: " + name

out = {
    "tool": "probe_negative.py",
    "target": "contest/BoardCraft/tools/check_v09_review.py",
    "review": str(REVIEW), "stage": str(STAGE),
    "baseline": "PASS",
    "controls": sum(1 for x in results if x["category"] == "positive_control" and x["passed"]),
    "probes": sum(1 for x in results if x["category"] == "negative_probe"),
    "probes_passed": sum(1 for x in results if x["category"] == "negative_probe" and x["passed"]),
    "cases": results,
}
(ROOT / "negative_probes.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("\nSUMMARY: baseline PASS, %d/%d negative probes rejected, %d positive controls PASS" % (
    out["probes_passed"], out["probes"], out["controls"]))
