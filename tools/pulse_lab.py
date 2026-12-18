"""Replay isolated faults on decoded Pulse data. Never write an EDA document."""
import argparse
import hashlib
import json
import sys

from shapely.affinity import translate
from shapely import Point

from contest_audit import ROOT, classes
from contest_pins import (load, native, native_names, pad_nets, readback, require,
                          semantics, sha)
from pulse_geometry import MM, physical, require_pad_gap, trace_copper
from pulse_revision import R1, patterns
from project_gate import run

F = ROOT / "examples/F_Pulse_R2"
PROJECT = F / "BoardCraft_F_Pulse_R2"
PCB = PROJECT / "pcb/PCB1.epcb2"
SCH = PROJECT / "sch/Main/P1.esch2"
OLD = R1 / "BoardCraft_F_Pulse/pcb/PCB1.epcb2"
EV = F / "evidence"
OUTPUT = ROOT / "review/lab-data.js"
SCENARIOS = ("pin", "cap", "pads", "usb", "via", "width")


def guard_files():
    sources = (SCH, PCB, OLD, EV / "schematic.json", EV / "native-rules.json",
               EV / "inventory.json", EV / "copper.json", ROOT / "profiles/contest-examples.json",
               ROOT / "profiles/pulse-land-patterns.json")
    return {f.relative_to(ROOT).as_posix(): sha(f) for f in sources}


def rejection(check, prefix):
    """Reject accidental positives and failures caused by an unrelated rule."""
    try:
        check()
    except ValueError as err:
        require(str(err).startswith(prefix), f"Unexpected check failure: {err}")
        return str(err)
    raise ValueError(f"Missed injected fault: {prefix}")


def sample(value, code="", detail="", **metrics):
    return dict(value=value, code=code, detail=detail, **metrics)


def sequence(probe, values):
    rows = [probe(v) for v in values]
    require(not rows[0]["code"] and rows[-1]["code"], "Expected clean baseline and failing challenge")
    require(probe(values[0]) == rows[0], "Restoration failed")
    return rows


def replay():
    before = guard_files()
    for folder in (R1, F):
        require(run(folder)["status"] == "ok", f"Blocked baseline: {folder.name}")
    inv = load(EV / "inventory.json")
    policy = load(ROOT / "profiles/contest-examples.json")["BoardCraft_F_Pulse"]
    board, _, pads, _ = physical(PCB)
    copper = trace_copper(board, pads, sha(PCB))
    require(copper == load(EV / "copper.json"), "Stale copper graph")
    _, page, library = native(SCH, "SCH_PAGE")
    sch = load(EV / "schematic.json")
    names = native_names(page, library, sch["pins"], board)
    nets = readback(sch)
    pin = "U2.47"
    require(nets == pad_nets(board) and names[pin] == "VSS_3" and nets[pin] == "GND", "Changed VSS reference")
    trials = {}

    def check_net(net):
        # Both simulated logical maps receive the same wrong net.
        sch_map = {**nets, pin:net}
        pcb_map = {**pad_nets(board), pin:net}
        require(sch_map == pcb_map, "Unexpected pin mismatch")
        issues = semantics(names, sch_map, inv, policy)["errors"]
        require(issues == ([] if net == "GND" else [f"EXPECTED_NET {pin} expected GND, observed '{net}'"]),
                "Expected pin rule did not isolate the wrong rail")
        return sample(net, "EXPECTED_NET" if issues else "", " ".join(issues), equal=True)

    trials["pin"] = sequence(check_net, ["GND", "VBUS", "3V3"])
    loop = copper["loops"]["U2.48"]
    require(loop["cap"] == "C7" and len(loop["supply"]) == 4, "Changed supply topology")
    lines = [i.split(":")[1] for i in loop["supply"][1:-1]]
    start = board["LINE", lines[0]]
    node = Point(start["startX"], start["startY"])
    require(pads["C7.1"][2].covers(node), "Missing capacitor junction")

    def move_cap(distance):
        moved = {k:(n, layer, translate(g, -distance) if k.startswith("C7.") else g)
                 for k, (n, layer, g) in pads.items()}
        pad = moved["C7.1"][2]
        length = pad.centroid.distance(moved["U2.48"][2].centroid) * MM
        err = ""
        if not pad.covers(node):
            err = rejection(lambda: trace_copper(board, moved), "Unjustified width change ('3V3', 1, 920, 916)")
        else:
            trace_copper(board, moved)
        return sample(distance, "WIDTH_NODE" if err else "", err, mm=round(length,4))

    trials["cap"] = sequence(move_cap, [0, 80, 160, 240])
    a, b = "C10.1", "C14.1"
    require(pads[a][0] == pads[b][0] == "3V3", "Changed same-net pair")
    lower, upper = pads[a][2], pads[b][2]
    gap = round(lower.distance(upper), 6)

    def move_pads(distance):
        shifted = translate(upper, yoff=-distance)
        def check():
            return require_pad_gap(a, lower, b, shifted)
        err = ""
        if distance >= gap:
            err = rejection(check, "Overlapping pads C10.1 / C14.1")
        else:
            check()
        return sample(distance, "PAD_CONTACT" if err else "", err, gap=round(gap-distance, 6))

    trials["pads"] = sequence(move_pads, [0, 40, gap, 80])

    def switch_usb(revision):
        # Substitute only the USB1 local pad set. No attempt to route or fabricate it.
        result = patterns(PCB if revision == "R2" else OLD)
        require(not result["blocked"], "Cannot compare drawing")
        usb = result["checked"]["USB1"]
        count = usb["differences"]
        require(len(usb["pads"]) == 10 and count == (0 if revision == "R2" else 10), "USB drawing mismatch")
        return sample(revision, "DRAWING_DELTA" if count else "", f"{count}/10", count=count,
                      pads=[p["actual"] for p in usb["pads"]])

    trials["usb"] = sequence(switch_usb, ["R2", "R1"])
    via, = loop["return_vias"]["C7.2"]
    key = ("VIA",via.split(":")[1])
    require(board[key]["netName"] == "GND" and loop["ground_via_pair"][0] == via, "Wrong via")

    def remove_via(present):
        trial = board.copy()
        if present:
            trace_copper(trial, pads)
            return sample(1)
        del trial[key]
        detail = rejection(lambda: trace_copper(trial, pads), "Missing local return via U2.48")
        return sample(0, "LOCAL_RETURN", detail)

    trials["via"] = sequence(remove_via, [1, 0])
    power, = [r for r in classes(policy, EV, board, inv)["checked"] if "3V3" in r["nets"]]
    minimum, default, _ = power["layers"]["1"]
    require(power["unit"] == "mil" and all(board["LINE",i]["width"] == minimum for i in lines),
            "Changed 3V3 segment")

    def narrow(width):
        trial = board.copy()
        for i in lines:
            trial["LINE",i] = {**board["LINE",i], "width":width}
        if width < minimum:
            detail = rejection(lambda: trace_copper(trial, pads), "Power width 3V3 ")
            return sample(width, "POWER_MIN", detail)
        trace_copper(trial, pads)
        return sample(width)

    trials["width"] = sequence(narrow, [minimum, 9, 8])
    require(before == guard_files(), "Source changed during replay")
    refs = ("C7.1","C7.2","U2.47","U2.48","C10.1","C10.2","C14.1","C14.2")
    # This Git-managed JSON profile may use CRLF in Windows checkouts. Keep the
    # source-change guards byte-exact and normalize only its published digest.
    policy_path = "profiles/contest-examples.json"
    before.pop(policy_path)
    policy_bytes = (ROOT / policy_path).read_bytes().replace(b"\r\n", b"\n")
    return dict(sources=before, policy_sha256_lf=hashlib.sha256(policy_bytes).hexdigest(),
                baseline=sha(PCB), original=sha(OLD), trials=trials,
                config=dict(pin=pin, name=names[pin], expected=policy["expected_pins"][pin],
                            minimum=minimum, default=default, node=[node.x,node.y],
                            lines=["line:"+i for i in lines], via=via,
                            otherVia=loop["ground_via_pair"][2], plane=loop["ground_via_pair"][1],
                            pads={r:[round(n,6) for n in pads[r][2].bounds] for r in refs},
                            target=[p["target"] for p in patterns(PCB)["checked"]["USB1"]["pads"]]),
                live_eda=False, production_release=False)


def payload(report):
    return "window.PULSE_LAB = " + json.dumps(report, ensure_ascii=False, sort_keys=True,
                                            separators=(",",":")).replace("<", r"\u003c") + ";\n"


def verify(report):
    require(OUTPUT.read_text(encoding="utf-8") == payload(report), "Lab evidence is stale")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--write", action="store_true", help="Rebuild only review/lab-data.js")
    modes.add_argument("--check", action="store_true", help="Verify saved browser evidence (default)")
    parser.add_argument("--case", choices=SCENARIOS, help="Print one scenario after full replay")
    args = parser.parse_args()
    try:
        report = replay()
        if args.write:
            OUTPUT.write_text(payload(report), encoding="utf-8", newline="\n")
        verify(report)
        for key in SCENARIOS:
            if args.case and args.case != key:
                continue
            rows = report["trials"][key]
            print(key.ljust(6), " / ".join(f"{v['value']}={v['code'] or 'OK'}" for v in rows), "/ restored")
            if args.case:
                for row in rows:
                    print(" ", row["value"], row["detail"] or "OK")
        print("Pulse R2 | six isolated offline checks | no live EDA | production HOLD")
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"Lab blocked: {error}")
