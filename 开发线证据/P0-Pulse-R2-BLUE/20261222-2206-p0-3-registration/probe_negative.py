"""P0-3 negative probes: the rule gate must fail loudly on missing/stale entries.

Each case builds an isolated throwaway copy of the workspace skeleton (real gate
script + the files it checks), mutates exactly one item, then runs the real gate
as a subprocess.  The live workspace is never modified.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WS = ROOT.parents[2]
EVID = "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09"
SKELETON = [
    "AGENTS.md",
    "engineering/WORKFLOW.md",
    "engineering/tools/check_pcb_rule_gate.py",
    "engineering/tools/check_pcb_stage.py",
    "engineering/standards/PCB_LAYOUT_ROUTING.md",
    "engineering/standards/PCB_RULE_PROFILE.md",
    "engineering/standards/PCB_STAGE_REVIEW.md",
    "engineering/standards/HARDWARE_RULE_ROUTING.md",
    "engineering/standards/HARDWARE_DESIGN_WORKFLOW.md",
    "engineering/notes/PCB_LAYOUT_RULES_RESEARCH_20261028.md",
    "engineering/PROJECT_TEMPLATE/PCB_REVIEW.md",
    "engineering/PROJECT_TEMPLATE/DESIGN_RULES.md",
    "engineering/PROJECT_TEMPLATE/DESIGN_EVIDENCE.md",
    "contest/BoardCraft/tools/check_v09_review.py",
    "contest/BoardCraft/tests/test_check_v09_review.py",
    EVID + "/evidence/equivalence-v2.json",
    EVID + "/PCB_STAGE_FINAL.json",
]
GATE = "engineering/tools/check_pcb_rule_gate.py"


def build(dest):
    for rel in SKELETON:
        src, dst = WS / rel, dest / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    return dest / GATE


def run(gate):
    r = subprocess.run([sys.executable, "-B", str(gate)], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr)


def drop_text(root, rel, token):
    p = root / rel
    text = p.read_text(encoding="utf-8-sig")
    assert token in text, "probe setup: %s not found in %s" % (token, rel)
    p.write_text(text.replace(token, "", 1), encoding="utf-8")


def mutate_stage(root, fn):
    p = root / EVID / "PCB_STAGE_FINAL.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    fn(d)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


CASES = [
    ("missing_v09_gate_tool", "P0-3 required V09 review gate tool missing",
     lambda root: (root / "contest/BoardCraft/tools/check_v09_review.py").unlink()),
    ("missing_v09_gate_test", "P0-3 required V09 gate regression test missing",
     lambda root: (root / "contest/BoardCraft/tests/test_check_v09_review.py").unlink()),
    ("missing_equivalence_v2", "P0-3 required equivalence-v2 evidence missing",
     lambda root: (root / EVID / "evidence/equivalence-v2.json").unlink()),
    ("v09_entry_removed_AGENTS", "V09 gate entry missing from AGENTS.md",
     lambda root: drop_text(root, "AGENTS.md", "check_v09_review.py")),
    ("v09_entry_removed_routing", "V09 gate entry missing from rule routing",
     lambda root: drop_text(root, "engineering/standards/HARDWARE_RULE_ROUTING.md", "check_v09_review.py")),
    ("v2_entry_removed_stage_standard", "equivalence-v2 entry missing from stage-review standard",
     lambda root: drop_text(root, "engineering/standards/PCB_STAGE_REVIEW.md", "equivalence-v2.json")),
    ("v2_not_registered", "equivalence_v2 missing from stage artifacts",
     lambda root: mutate_stage(root, lambda d: d["artifacts"].pop("equivalence_v2"))),
    ("v2_registered_sha_stale", "equivalence_v2 SHA-256 is stale",
     lambda root: mutate_stage(root, lambda d: d["artifacts"]["equivalence_v2"].__setitem__("sha256", "0" * 64))),
    ("v2_registered_path_wrong", "equivalence_v2 artifact path mismatch",
     lambda root: mutate_stage(root, lambda d: d["artifacts"]["equivalence_v2"].__setitem__("path", "wrong.json"))),
]

results = []
with tempfile.TemporaryDirectory() as folder:
    baseline_root = Path(folder) / "baseline"
    baseline_root.mkdir()
    gate = build(baseline_root)
    code, out = run(gate)
    ok = code == 0 and "PCB rule gate OK" in out
    print("CONTROL", "OK  " if ok else "FAIL", "untouched skeleton", out.strip()[:180])
    results.append({"case": "control_untouched_skeleton", "category": "positive_control",
                    "passed": ok, "exit": code, "output": out.strip()[:400]})
    assert ok, "baseline skeleton did not pass; probe setup is wrong"

    for name, marker, mutate in CASES:
        case_root = Path(folder) / name
        case_root.mkdir()
        g = build(case_root)
        mutate(case_root)
        code, out = run(g)
        passed = code != 0 and marker in out
        print("PROBE ", "OK  " if passed else "FAIL", name, "| exit", code, "|", out.strip()[:200])
        results.append({"case": name, "category": "negative_probe", "expected_marker": marker,
                        "passed": passed, "exit": code, "output": out.strip()[:400]})

probes = [r for r in results if r["category"] == "negative_probe"]
summary = {
    "tool": "probe_negative.py",
    "target": "engineering/tools/check_pcb_rule_gate.py",
    "method": "isolated throwaway workspace skeleton + subprocess run of the real gate",
    "baseline": "PASS",
    "controls": 1,
    "probes": len(probes),
    "probes_passed": sum(r["passed"] for r in probes),
    "cases": results,
}
(ROOT / "negative_probes.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                                           encoding="utf-8", newline="\n")
assert summary["probes_passed"] == len(probes), "some negative probes were not rejected"
print("\nSUMMARY: baseline PASS, %d/%d negative probes rejected" % (
    summary["probes_passed"], len(probes)))
