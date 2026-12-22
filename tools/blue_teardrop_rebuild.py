"""Rebuild applicable TEARDROP records in an independent native PCB copy.

The algorithm is the same as repro_codex/finish.py (line-end tears to same-net
vias and eligible pads). It never edits the source file and refuses to run
unless the supplied first-pass record shows 0 DRC errors and 0 ratlines.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

from contest_pins import attrs, native, records, require


def key(s):
    return hashlib.sha256(("BCContest-Repro-" + s).encode()).hexdigest()[:16]


def rot(x, y, a):
    a = math.radians(a)
    return round(x * math.cos(a) - y * math.sin(a), 4), round(
        x * math.sin(a) + y * math.cos(a), 4)


def pos(c, x, y):
    dx, dy = rot(-x if c.get("isMirror") else x, y, c.get("angle", c.get("rotation", 0)))
    return round(c["x"] + dx, 4), round(c["y"] + dy, 4)


def rebuild(pcb, first_pass, out):
    require(pcb.is_file(), "PCB not found")
    require(not out.exists(), "Use a new output file")
    raw = Path(first_pass).read_text(encoding="utf-8")
    candidates = [ln for ln in raw.splitlines() if ln.strip().startswith("{")]
    require(candidates, "First-pass record has no JSON envelope")
    fp = json.loads(candidates[-1])
    value = fp.get("value", fp)
    result = value.get("result", value)
    require(not result.get("drc") and result.get("rat", {}).get("total") == 0,
            "First-pass DRC/ratlines must be clean before teardrops")
    uid, board, libs = native(pcb, "PCB", "FOOTPRINT")
    existing = records(board, "TEARDROP")
    comps = records(board, "COMPONENT")
    fps = attrs(board, "Footprint")

    holes = [(i, v["netName"], v["centerX"], v["centerY"], v["viaDiameter"] / 2.0, 0)
             for i, v in records(board, "VIA").items()]
    for i, v in records(board, "PAD_NET").items():
        _, cid, _, pid = json.loads(i)
        c = comps.get(cid)
        fid = fps.get(cid)
        p = libs.get(fid, {}).get(("PAD", pid)) if fid else None
        if not p or not c or c["layerId"] != 1:
            continue
        w = p["defaultPad"]
        r = min(w["width"], w["height"]) / 2.0
        if r < 12 or r > 42:
            continue
        px, py = pos(c, p["centerX"], p["centerY"])
        holes.append((cid + str(pid), v["padNet"] or "", px, py, r,
                      1 if p["layerId"] == 1 else 0))

    added = []
    for i, v in records(board, "LINE").items():
        if v["layerId"] not in (1, 2):
            continue
        ax, ay = v["startX"], v["startY"]
        bx, by = v["endX"], v["endY"]
        length = math.hypot(bx - ax, by - ay)
        if length == 0:
            continue
        w = v["width"] / 2.0
        for end in ("start", "end"):
            x, y = (ax, ay) if end == "start" else (bx, by)
            dx, dy = (bx - x, by - y) if end == "start" else (ax - x, ay - y)
            a, b0 = dx / length, dy / length
            for ref, net, px, py, r, layer in holes:
                if net != v["netName"] or not net:
                    continue
                if layer and layer != v["layerId"]:
                    continue
                if math.hypot(x - px, y - py) > 1.35 or length < r + 10 or w > r * 0.6:
                    continue
                def proj(u, z):
                    return [round(x + u * a - z * b0, 4), round(y + u * b0 + z * a, 4)]
                w1 = min(w + 2.6, r * 0.67)
                wide = 0.63 * r
                tip = r + 7
                ident = key(i + ref)
                if ident in existing:
                    continue
                path = [*proj(tip, w), "L", *proj(wide, w1), *proj(wide, -w1),
                        *proj(tip, -w), *proj(tip, w)]
                added.append(("TEARDROP", ident, dict(
                    partitionId="", netName=net, layerId=v["layerId"], path=path,
                    groupId=0, refs=[i, ref], locked=False)))
                break

    # Preserve the complete record stream, including library documents.
    src = pcb.read_text(encoding="utf-8-sig")
    tail = src.splitlines()
    if tail and not tail[-1].endswith("|"):
        tail[-1] += "|"
    for typ, ident, body in added:
        head = json.dumps({"type": typ, "ticket": len(tail) + 1, "id": ident},
                          separators=(",", ":"))
        tail.append(head + "||" + json.dumps(body, separators=(",", ":")) + "|")
    out.write_text("\n".join(tail) + "\n", encoding="utf-8", newline="\n")
    return dict(source_sha256=hashlib.sha256(pcb.read_bytes()).hexdigest(),
                output_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
                added=len(added),
                by_net={n: sum(1 for _, _, b in added if b["netName"] == n)
                        for n in sorted({b["netName"] for _, _, b in added})})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pcb", type=Path)
    ap.add_argument("--first-pass", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    print(json.dumps(rebuild(args.pcb, args.first_pass, args.out), ensure_ascii=False))


if __name__ == "__main__":
    main()
