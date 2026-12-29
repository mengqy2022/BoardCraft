"""Negative probes for check_preflight_closure.py (real gate via subprocess).

Each case mutates exactly one thing in a copy of the real closure contract and
requires the real gate to reject it with the expected label. One positive
control (unmutated) must pass. Read-only on the workspace.
"""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

W = Path("d:/workplace/workplace_Embedded")
GATE = W / "contest/BoardCraft/tools/check_preflight_closure.py"
SRC = W / "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json"
PY = sys.executable
BASE = json.loads(SRC.read_text(encoding="utf-8"))


def find(cid):
    for g in BASE["groups"].values():
        for c in g["criteria"]:
            if c["id"] == cid:
                return c
    raise KeyError(cid)


def mutate(name, fn, expect):
    d = copy.deepcopy(BASE)
    fn(d)

    def target(cid):
        for g in d["groups"].values():
            for c in g["criteria"]:
                if c["id"] == cid:
                    return c
    return (name, d, expect)


def M(cid, d):
    for g in d["groups"].values():
        for c in g["criteria"]:
            if c["id"] == cid:
                return c
    raise KeyError(cid)


cases = [
    mutate("high-trust claimed closed without attestation",
           lambda d: M("U3", d).update(status="closed"),
           "high-trust physical_sample closed without a signed attestation"),
    mutate("high-trust closed by design-recheck evidence",
           lambda d: M("U3", d).update(status="closed", evidence=[
               {"path": "examples/F_Pulse_R2/evidence/geometry.json",
                "sha256": BASE["binding"]["preflight_json"]["sha256"]}]),
           "missing or SHA mismatch"),
    mutate("partial promoted to closed with remaining left",
           lambda d: M("C1b", d).update(status="closed"),
           "closed but remaining is not empty"),
    mutate("blocked given an attestation",
           lambda d: M("S2", d)["evidence"].append(
               {"attestation": {"signer": "X", "date": "2026-12-22", "original_sha256": "a" * 64}}),
           "blocked but carries an attestation"),
    mutate("expected_exit_now faked to 0",
           lambda d: d["gate_contract"].update(expected_exit_now=0),
           "expected_exit_now must be 2"),
    mutate("production_release flipped true",
           lambda d: d["binding"].update(preflight_production_release=True),
           "production_release must be false"),
    mutate("hardware_tested flipped true",
           lambda d: d["binding"].update(preflight_hardware_tested=True),
           "hardware_tested must be false"),
    mutate("stale binding digest",
           lambda d: d["binding"]["pcb"].update(sha256="0" * 64),
           "missing or SHA mismatch"),
    mutate("forbidden claim inserted",
           lambda d: d.update(note="实测通过"),
           "forbidden claim present"),
    mutate("scope disclaimer removed",
           lambda d: d.update(scope_disclaimer=""),
           "scope disclaimer missing"),
    mutate("criterion deleted",
           lambda d: d["groups"]["LED1"]["criteria"].pop(),
           "criteria_count disagrees"),
    mutate("status_counts tampered",
           lambda d: d["status_counts"].update(blocked=0),
           "status_counts disagrees"),
    mutate("acceptance_test removed",
           lambda d: M("U4a", d).pop("acceptance_test"),
           "missing field acceptance_test"),
    mutate("external input coverage dropped",
           lambda d: d["external_inputs_required"][4].update(**{"for": ["L3"]}),
           "external inputs do not cover"),
    mutate("schema changed",
           lambda d: d.update(schema="other"),
           "schema mismatch"),
    mutate("evidence_types enumeration narrowed",
           lambda d: d["evidence_types"].pop("measurement"),
           "evidence_types must match"),
]

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    results = []
    for name, d, expect in cases:
        p = tmp / (name.replace(" ", "_")[:40] + ".json")
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        r = subprocess.run([PY, "-B", str(GATE), str(p)], capture_output=True, text=True)
        ok = r.returncode == 1 and expect in r.stdout
        results.append(dict(case=name, expected=expect, passed=ok,
                            exit=r.returncode,
                            hit=[l.strip() for l in r.stdout.splitlines() if "FAIL:" in l][:3]))
    p = tmp / "positive_control.json"
    p.write_text(SRC.read_text(encoding="utf-8"), encoding="utf-8")
    r = subprocess.run([PY, "-B", str(GATE), str(p)], capture_output=True, text=True)
    control = dict(case="positive control (unmutated)", passed=r.returncode == 0,
                   exit=r.returncode, out=r.stdout.strip().splitlines()[0] if r.stdout else "")

out = {"schema": "p1-1-preflight-closure-negative-probes-v1",
       "gate": str(GATE.relative_to(W)).replace("\\", "/"),
       "probes": len(cases), "probes_passed": sum(x["passed"] for x in results),
       "controls": 1, "controls_passed": int(control["passed"]),
       "cases": results, "positive_control": control}
(W / "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/negative_probes.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
for x in results:
    print(("OK  " if x["passed"] else "FAIL"), x["case"], "->", x["hit"])
print(("OK  " if control["passed"] else "FAIL"), control["case"], "|", control["out"])
print("TOTAL", out["probes_passed"], "/", out["probes"], "+ control", out["controls_passed"])
sys.exit(0 if out["probes_passed"] == out["probes"] and out["controls_passed"] else 1)
