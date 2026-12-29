"""P1-1 negative probes: the workspace rule gate must fail loudly on a missing
or dishonest preflight-closure entry. Isolated skeleton, real gate subprocess.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WS = Path(__file__).resolve().parents[3]
CLOSURE_DIR = "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure"
EVID = "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09"
SKELETON = [
    "AGENTS.md", "engineering/WORKFLOW.md",
    "engineering/tools/check_pcb_rule_gate.py", "engineering/tools/check_pcb_stage.py",
    "engineering/standards/PCB_LAYOUT_ROUTING.md", "engineering/standards/PCB_RULE_PROFILE.md",
    "engineering/standards/PCB_STAGE_REVIEW.md", "engineering/standards/HARDWARE_RULE_ROUTING.md",
    "engineering/standards/HARDWARE_DESIGN_WORKFLOW.md",
    "engineering/notes/PCB_LAYOUT_RULES_RESEARCH_20261028.md",
    "engineering/PROJECT_TEMPLATE/PCB_REVIEW.md",
    "engineering/PROJECT_TEMPLATE/DESIGN_RULES.md",
    "engineering/PROJECT_TEMPLATE/DESIGN_EVIDENCE.md",
    "contest/BoardCraft/tools/check_v09_review.py",
    "contest/BoardCraft/tests/test_check_v09_review.py",
    "contest/BoardCraft/tools/check_preflight_closure.py",
    "contest/BoardCraft/tests/test_check_preflight_closure.py",
    EVID + "/evidence/equivalence-v2.json", EVID + "/PCB_STAGE_FINAL.json",
    CLOSURE_DIR + "/preflight_closure.json",
    CLOSURE_DIR + "/offline_recheck.json",
    CLOSURE_DIR + "/external_sources.json",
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
    return r.returncode, r.stdout + r.stderr


def drop_text(root, rel, token):
    p = root / rel
    t = p.read_text(encoding="utf-8-sig")
    assert token in t, "probe setup: %s not in %s" % (token, rel)
    p.write_text(t.replace(token, "", 1), encoding="utf-8")


def mutate_contract(root, fn):
    p = root / CLOSURE_DIR / "preflight_closure.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    fn(d)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


CASES = [
    ("missing_closure_gate_tool", "P1-1 required preflight closure gate tool missing",
     lambda r: (r / "contest/BoardCraft/tools/check_preflight_closure.py").unlink()),
    ("missing_closure_gate_test", "P1-1 required preflight closure regression test missing",
     lambda r: (r / "contest/BoardCraft/tests/test_check_preflight_closure.py").unlink()),
    ("missing_closure_contract", "P1-1 required preflight four-group contract missing",
     lambda r: (r / CLOSURE_DIR / "preflight_closure.json").unlink()),
    ("missing_offline_recheck", "P1-1 required offline design recheck missing",
     lambda r: (r / CLOSURE_DIR / "offline_recheck.json").unlink()),
    ("gate_entry_removed_AGENTS", "preflight closure gate entry missing from AGENTS.md",
     lambda r: drop_text(r, "AGENTS.md", "check_preflight_closure.py")),
    ("contract_entry_removed_routing", "preflight closure contract entry missing from rule routing",
     lambda r: drop_text(r, "engineering/standards/HARDWARE_RULE_ROUTING.md", "preflight_closure.json")),
    ("gate_entry_removed_stage_standard", "preflight closure gate entry missing from stage-review standard",
     lambda r: drop_text(r, "engineering/standards/PCB_STAGE_REVIEW.md", "check_preflight_closure.py")),
    ("exit_code_faked_to_0", "preflight closure must expect --require-ready exit 2",
     lambda r: mutate_contract(r, lambda d: d["gate_contract"].update(expected_exit_now=0))),
    ("production_release_faked", "production_release must be false",
     lambda r: mutate_contract(r, lambda d: d["binding"].update(preflight_production_release=True))),
    ("claimed_fully_closed", "closure cannot be fully closed without external inputs",
     lambda r: mutate_contract(r, lambda d: d["status_counts"].update(closed=d["criteria_count"]))),
    ("offline_recheck_stale", "offline_recheck SHA-256 is stale against the closure contract",
     lambda r: (r / CLOSURE_DIR / "offline_recheck.json").write_text(
         (r / CLOSURE_DIR / "offline_recheck.json").read_text(encoding="utf-8") + "\n", encoding="utf-8")),
]

results = []
with tempfile.TemporaryDirectory() as folder:
    base = Path(folder) / "baseline"
    base.mkdir()
    code, out = run(build(base))
    control = dict(case="positive control (unmutated skeleton)", passed=code == 0, exit=code,
                   out=out.strip().splitlines()[0] if out.strip() else "")
    for name, expect, fn in CASES:
        root = Path(folder) / name
        root.mkdir()
        build(root)
        fn(root)
        code, out = run(root / GATE)
        ok = code == 1 and expect in out
        results.append(dict(case=name, expected=expect, passed=ok, exit=code,
                            hit=out.strip().splitlines()[-1] if out.strip() else ""))

out = {"schema": "p1-1-preflight-rule-gate-probes-v1", "probes": len(CASES),
       "probes_passed": sum(x["passed"] for x in results), "cases": results,
       "positive_control": control}
(WS / CLOSURE_DIR / "rule_gate_probes.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
for x in results:
    print(("OK  " if x["passed"] else "FAIL"), x["case"], "->", x["hit"][:150])
print(("OK  " if control["passed"] else "FAIL"), control["case"], "|", control["out"][:150])
print("TOTAL", out["probes_passed"], "/", out["probes"], "+ control", int(control["passed"]))
sys.exit(0 if out["probes_passed"] == out["probes"] and control["passed"] else 1)
