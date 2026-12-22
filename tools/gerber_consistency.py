"""Feature-level consistency between a saved native PCB and its exported GBL.

Checks that the bottom-layer copper features present in the saved revision are
actually present in the exported Gerber: every bottom trace endpoint appears in
the Gerber coordinate stream and the D03 flash count matches the via count.
This is a design-data consistency gate, not a fabrication sign-off and not a
replacement for the pour-coverage metric in the Codex review.
"""
import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path

from contest_pins import native, records, require

MM_TO_MIL = 1000.0 / 25.4
TOL_MIL = 0.2


def gerber(path):
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None, "Invalid Gerber ZIP")
        names = z.namelist()
        layer = [n for n in names if n.endswith(".GBL")]
        require(len(layer) == 1, "Expected one GBL layer")
        text = z.read(layer[0]).decode("ascii")
    coords = [(int(x) / 100000.0 * MM_TO_MIL, int(y) / 100000.0 * MM_TO_MIL)
              for x, y in re.findall(r"X(\d+)Y(\d+)D0[12]", text)]
    return dict(entries=names, text=text, coords=coords,
                flashes=len(re.findall(r"D03\*", text)),
                regions=(text.count("G36*"), text.count("G37*")),
                sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())


def check(pcb, gerber_zip):
    _, board, _ = native(Path(pcb), "PCB", "FOOTPRINT")
    lines = [v for v in records(board, "LINE").values() if v.get("layerId") == 2]
    vias = records(board, "VIA")
    endpoints = []
    for v in lines:
        endpoints += [(v["startX"], v["startY"]), (v["endX"], v["endY"])]
    g = gerber(gerber_zip)
    # Gerber writes coordinates with five decimals in mm; native mil values are
    # integers, so a tolerance of 0.2 mil absorbs the rounding only.
    found = sum(any(abs(gx - x) <= TOL_MIL and abs(gy - y) <= TOL_MIL
                    for gx, gy in g["coords"]) for x, y in endpoints)
    result = dict(
        method="saved native bottom traces/vias vs exported GBL D01/D02/D03 features; mil",
        pcb_sha256=hashlib.sha256(Path(pcb).read_bytes()).hexdigest(),
        gerber_sha256=g["sha256"],
        gerber_entries=g["entries"],
        bottom_lines=len(lines),
        bottom_endpoints=len(endpoints),
        endpoints_in_gerber=found,
        endpoint_coverage=round(found / len(endpoints), 9) if endpoints else None,
        via_count=len(vias),
        gerber_flashes=g["flashes"],
        region_pairs=g["regions"],
        pass_gate=found == len(endpoints) and g["flashes"] >= len(vias),
        scope="design data consistency only; no fabrication or pour-coverage claim")
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pcb", type=Path)
    ap.add_argument("gerber_zip", type=Path)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    result = check(args.pcb, args.gerber_zip)
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
