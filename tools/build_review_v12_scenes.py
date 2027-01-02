"""Attach real native-coordinate vector scenes to historical cases in review_v1.2/data.js.

The public review/data.js intentionally keeps historical cases at count-level evidence.
The local v1.2 review page can additionally draw true vector routing from the archived
native PCB1.epcb2 files (same coordinates as the recorded PCB replay frames).
Never fabricate geometry: footprints missing from the library are omitted and counted.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contest_pins import attrs, native, records, require

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = Path("E:/BoardCraft-Local-Evidence-20261230")
OUT = ROOT / "review_v1.2" / "data.js"

SOURCES = {
    "F": [
        "examples/F_Pulse/BoardCraft_F_Pulse/pcb/PCB1.epcb2",
    ],
    "F_R2": [
        "examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2",
    ],
    "A": [
        "examples/A_Button_LED/repro_codex/BoardCraft_A_Codex/pcb/PCB1.epcb2",
        "examples/A_Button_LED/录制工程快照/pcb/PCB1.epcb2",
    ],
    "B": [
        "examples/B_STM32_MinSys/repro_codex/BoardCraft_B_Codex/pcb/PCB1.epcb2",
        "examples/B_STM32_MinSys/录制工程快照/最终_20261213_2035/pcb/PCB1.epcb2",
    ],
    "C": [
        "examples/C_GD32_4Layer/repro_codex/BoardCraft_C_Codex/pcb/PCB1.epcb2",
    ],
    "D": [
        "examples/D_0_20mA/repro_codex/BoardCraft_D_Codex/pcb/PCB1.epcb2",
    ],
    "E": [
        "examples/E_STM32G474RET6/repro_codex/BoardCraft_E_Codex/pcb/PCB1.epcb2",
    ],
    "D′": [
        "examples/D_0_20mA/repro_codex/U6_GND/BoardCraft_D_U6_GND/pcb/PCB1.epcb2",
    ],
}


def find_pcb(rel_list):
    for rel in rel_list:
        for base in (ROOT, ARCHIVE):
            path = base / rel
            if path.is_file():
                return path
    raise FileNotFoundError(rel_list)


def outline_points(board):
    """Convert layer-11 POLY records to polygon vertices in native mil coordinates."""
    points = []
    for poly in records(board, "POLY").values():
        if poly.get("layerId") != 11:
            continue
        path = poly.get("path") or []
        if path and path[0] == "R":
            _, x, y, w, h, _, _ = path[:7]
            points.extend([[x, y], [x + w, y], [x + w, y - h], [x, y - h]])
        elif len(path) > 2 and path[2] == "L":
            pts = [(float(path[0]), float(path[1]))]
            pts.extend((float(path[i]), float(path[i + 1])) for i in range(3, len(path) - 1, 2))
            points.extend([list(p) for p in pts])
    return points


def board_scene(path):
    _, board, footprints = native(path, "PCB", "FOOTPRINT")
    pads, lines, vias, labels, holes = [], [], [], [], []
    refs, fps = attrs(board, "Designator"), attrs(board, "Footprint")
    omitted = 0
    for key, net in records(board, "PAD_NET").items():
        _, i, n, pid = json.loads(key)
        fp_key = fps.get(i)
        if fp_key not in footprints:
            omitted += 1
            continue
        part = board["COMPONENT", i]
        fp = footprints[fp_key]
        if ("PAD", pid) not in fp:
            omitted += 1
            continue
        p = fp["PAD", pid]
        shape = p["defaultPad"]
        hole = p.get("hole") or {}
        pads.append([refs[i] + "." + n, net["padNet"], part["x"], part["y"], part["angle"],
                     p["centerX"], p["centerY"], p["padAngle"], shape["width"], shape["height"],
                     shape["padType"], hole.get("width", 0), hole.get("height", 0),
                     p.get("relativeAngle", 0), p["padOffsetX"], p["padOffsetY"]])
    for ident, v in records(board, "LINE").items():
        lines.append([v[k] for k in ("netName", "layerId", "startX", "startY", "endX", "endY", "width")] + ["line:" + ident])
    for ident, v in records(board, "VIA").items():
        vias.append([v[k] for k in ("netName", "centerX", "centerY", "viaDiameter", "holeDiameter")] + ["via:" + ident])
    for v in records(board, "PAD").values():
        holes.append([v["centerX"], v["centerY"], v["hole"]["width"]])
    for v in list(records(board, "STRING").values()) + list(records(board, "ATTR").values()):
        if v.get("text") or v.get("valueVisible"):
            labels.append([v.get("text") or v["value"], v["x"], v["y"], v["fontSize"]])
    return dict(pads=pads, lines=lines, vias=vias, labels=labels, holes=holes,
                outline=outline_points(board), omitted_pads=omitted)


def payload(cases):
    return "window.CASES = " + json.dumps(cases, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c") + ";\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    text = OUT.read_text(encoding="utf-8")
    cases = json.loads(text.split("=", 1)[1].strip().rstrip(";"))
    changed = []
    for row in cases:
        entries = [(row["key"], row)]
        if row.get("r2"):
            entries.append(("F_R2", row["r2"]))
        for key, target in entries:
            if key not in SOURCES:
                continue
            path = find_pcb(SOURCES[key])
            scene = board_scene(path)
            target["scene"] = scene
            target["scene_meta"] = {
                "source": ("" if path.is_relative_to(ROOT) else "[本地归档] ") +
                          (path.relative_to(ROOT) if path.is_relative_to(ROOT) else path.relative_to(ARCHIVE)).as_posix(),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "pads": len(scene["pads"]),
                "lines": len(scene["lines"]),
                "vias": len(scene["vias"]),
                "labels": len(scene["labels"]),
                "holes": len(scene["holes"]),
                "omitted_pads": scene["omitted_pads"],
                "note": "按原生 PCB1.epcb2 坐标抽取（layer 11 板框 / LINE / VIA / PAD_NET）；省略铺铜与泪滴。"
            }
            changed.append((key, len(scene["pads"]), len(scene["lines"]), len(scene["vias"]), scene["omitted_pads"]))
    out = payload(cases)
    if args.check:
        require(text == out, "Rebuild review_v1.2/data.js vector scenes")
    else:
        OUT.write_text(out, encoding="utf-8", newline="\n")
    for item in changed:
        print("CASE %-4s pads=%-4d lines=%-4d vias=%-4d omitted_pads=%d" % item)
    print("Review v1.2 scenes verified", len(out), "bytes")


if __name__ == "__main__":
    main()
