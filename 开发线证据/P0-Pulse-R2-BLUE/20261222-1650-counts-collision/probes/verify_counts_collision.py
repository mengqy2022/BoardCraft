"""P0.3-04 verification: counts_collision_mutated_pcb under the sealed contract.

Reuses the exact construction of the third-round redteam T2 (mutate one LINE
startX so all feature counts stay identical), but drives it through the new
upstream seal step.  A legacy (unsealed) capture must now be refused by bind;
a sealed capture must bind and rebuild; the same sealed capture must NOT be
re-bindable to the content-mutated PCB.

Usage: verify_counts_collision.py <BoardCraft repo> <20261222-0915-r2 base> <out.json>
"""
import json
import sys
import tempfile
from pathlib import Path

REPO = Path(sys.argv[1])
BASE = Path(sys.argv[2])
OUT = Path(sys.argv[3])
sys.path.insert(0, str(REPO / "tools"))
import blue_teardrop_rebuild as bt
import first_pass_probe as fp
from contest_pins import sha

PCB = BASE / "B_c26" / "pcb" / "PCB1.epcb2"
PRJ = BASE / "B_c26" / "BoardCraft_F_Pulse_R2.eprj3"
RAW = BASE / "first_pass_B.json"
UTC = "2026-12-22T06:00:00Z"

results = []


def rec(name, verdict, detail=""):
    results.append(dict(name=name, verdict=verdict, detail=str(detail)))
    print(f"[{verdict:14}] {name:38} {detail}")


def code(ex):
    return getattr(ex, "code", "") or type(ex).__name__


with tempfile.TemporaryDirectory() as td:
    tmp = Path(td)

    # 0) A legacy unsealed CLI capture is no longer acceptable evidence.
    try:
        bt.bind_first_pass(PCB, RAW, PRJ, tmp / "legacy.json", utc=UTC)
        rec("legacy_unsealed_capture", "FALSE_PASS", "bind accepted an unsealed envelope")
    except Exception as ex:
        rec("legacy_unsealed_capture", "rejected", code(ex) + " " + str(ex)[:80])

    # 1) The new upstream seal produces a digest matching the checked bytes.
    sealed = tmp / "sealed.json"
    r = fp.seal(PCB, RAW, sealed)
    rec("seal_matches_pcb",
        "PASS_expected" if r["pcb_sha256"] == sha(PCB) else "UNEXPECTED",
        r["pcb_sha256"])

    bound = bt.bind_first_pass(PCB, sealed, PRJ, tmp / "bound.json", utc=UTC)
    out_ok = tmp / "clean_out.epcb2"
    added = bt.rebuild(PCB, tmp / "bound.json", out_ok, project=PRJ)["added"]
    rec("sealed_bind_and_rebuild", "PASS_expected", "added=" + str(added))

    # 2) Redteam T2: same counts, different content.
    lines = PCB.read_text(encoding="utf-8-sig").splitlines()
    changed = False
    for i, l in enumerate(lines):
        if '"type":"LINE"' in l and "||" in l:
            head, body = l.split("||", 1)
            b = json.loads(body.rstrip("|"))
            if "startX" in b:
                b["startX"] = b["startX"] + 1
                lines[i] = head + "||" + json.dumps(b, separators=(",", ":")) + "|"
                changed = True
                break
    mutated = tmp / "mutated.epcb2"
    mutated.write_text("\n".join(lines) + "\n", encoding="utf-8")
    rec("counts_collision_setup",
        "PASS_expected" if (changed and bt._counts(mutated) == bt._counts(PCB)
                            and sha(mutated) != sha(PCB)) else "UNEXPECTED",
        "counts=" + json.dumps(bt._counts(mutated)))

    try:
        bt.bind_first_pass(mutated, sealed, PRJ, tmp / "launder.json", utc=UTC)
        out2 = tmp / "mutated_out.epcb2"
        bt.rebuild(mutated, tmp / "launder.json", out2, project=PRJ)
        rec("counts_collision_mutated_pcb", "FALSE_PASS",
            "old first pass re-bound to mutated PCB")
    except Exception as ex:
        rec("counts_collision_mutated_pcb", "rejected", code(ex) + " " + str(ex)[:80])

    try:
        bt.validate_first_pass(mutated, tmp / "bound.json", project=PRJ)
        rec("bound_record_on_mutated_pcb", "FALSE_PASS", "outer digest accepted")
    except Exception as ex:
        rec("bound_record_on_mutated_pcb", "rejected", code(ex))

verdicts = {r["verdict"] for r in results}
false_pass = [r["name"] for r in results if r["verdict"] in ("FALSE_PASS", "UNEXPECTED")]
overall = "PASS" if not false_pass else "FAIL"
OUT.write_text(json.dumps(dict(
    label="P0.3-04 counts_collision closure (self-test, NOT independent review)",
    overall=overall, false_pass=false_pass, results=results),
    ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("OVERALL", overall, "verdicts", sorted(verdicts))
