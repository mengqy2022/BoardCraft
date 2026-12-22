"""Render a same-scale, same-layer BLUE before/after diff as a standalone SVG.

The two boards share one coordinate frame; a viewport is fitted to the BLUE
corridor plus margin. Original copper is grey, BLUE additions are red, BLUE
removals are dashed blue, and the other nets are drawn faintly for context.
"""
import argparse
import hashlib
import json
from pathlib import Path

from contest_pins import native, records, require

MM = 0.0254
COLORS = {
    "keep_other": "#c8cdd4",
    "removed": "#2f6fed",
    "added": "#d92b2b",
    "pad": "#8892a0",
    "grid": "#e8ebef",
}


def load(path):
    uid, b, fp = native(Path(path), "PCB", "FOOTPRINT")
    lines = []
    for _, v in records(b, "LINE").items():
        lines.append(dict(net=v.get("netName") or "", layer=v["layerId"],
                          x1=v["startX"], y1=v["startY"], x2=v["endX"], y2=v["endY"],
                          w=v["width"]))
    vias = [dict(net=v.get("netName") or "", x=v["centerX"], y=v["centerY"],
                 d=v["viaDiameter"], h=v["holeDiameter"])
            for _, v in records(b, "VIA").items()]
    return lines, vias


def seg_key(s):
    return (s["net"], s["layer"], s["x1"], s["y1"], s["x2"], s["y2"], s["w"])


def diff(before, after):
    A, Av = load(before)
    B, Bv = load(after)
    ka = {seg_key(s) for s in A if s["net"] == "BLUE"}
    kb = {seg_key(s) for s in B if s["net"] == "BLUE"}
    via_a = {(v["net"], v["x"], v["y"]) for v in Av if v["net"] == "BLUE"}
    via_b = {(v["net"], v["x"], v["y"]) for v in Bv if v["net"] == "BLUE"}
    return dict(
        blue_removed=[dict(zip(("net", "layer", "x1", "y1", "x2", "y2", "w"), k))
                      for k in sorted(ka - kb)],
        blue_added=[dict(zip(("net", "layer", "x1", "y1", "x2", "y2", "w"), k))
                    for k in sorted(kb - ka)],
        blue_via_removed=[dict(zip(("net", "x", "y"), k)) for k in sorted(via_a - via_b)],
        blue_via_added=[dict(zip(("net", "x", "y"), k)) for k in sorted(via_b - via_a)],
        context_other=[s for s in B if s["net"] != "BLUE"],
        context_vias=[v for v in Bv if v["net"] != "BLUE"],
    )


def render(d, title, view_box=None):
    coords = []
    for s in d["blue_removed"] + d["blue_added"]:
        coords += [(s["x1"], s["y1"]), (s["x2"], s["y2"])]
    for v in d["blue_via_removed"] + d["blue_via_added"]:
        coords.append((v["x"], v["y"]))
    xs = [x for x, _ in coords]
    ys = [y for _, y in coords]
    x0, x1 = min(xs) - 120, max(xs) + 120
    y0, y1 = min(ys) - 120, max(ys) + 120
    if view_box:
        x0, y0, x1, y1 = view_box
    W, H = 1000, 740
    sx, sy = W / (x1 - x0), H / (y1 - y0)
    def X(x): return round((x - x0) * sx, 2)
    def Y(y): return round((y1 - y) * sy, 2)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
             f'width="{W}" height="{H}" font-family="Arial">',
             f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
             f'<text x="16" y="28" font-size="20" font-weight="bold">{title}</text>',
             f'<text x="16" y="50" font-size="12" fill="#5a6472">'
             f'BLUE: red = added, dashed blue = removed · native mil, equal scale</text>']
    for layer in (1, 2):
        lx = 16 + (layer - 1) * 500
        parts.append(f'<g transform="translate({lx},70)">')
        parts.append(f'<rect x="0" y="0" width="484" height="640" fill="#fafbfc" stroke="#d5dae1"/>')
        parts.append(f'<text x="10" y="22" font-size="15" font-weight="bold">'
                     f'{"Top layer" if layer == 1 else "Bottom layer"}</text>')
        # Context: other nets on this layer, faint.
        for s in d["context_other"]:
            if s["layer"] != layer:
                continue
            sw = max(1, round(s["w"] * min(sx, sy) * 0.55, 2))
            parts.append(f'<line x1="{X(s["x1"])}" y1="{Y(s["y1"])}" '
                         f'x2="{X(s["x2"])}" y2="{Y(s["y2"])}" '
                         f'stroke="{COLORS["keep_other"]}" stroke-width="{sw}" opacity="0.5"/>')
        for s in d["blue_removed"]:
            if s["layer"] != layer:
                continue
            parts.append(f'<line x1="{X(s["x1"])}" y1="{Y(s["y1"])}" '
                         f'x2="{X(s["x2"])}" y2="{Y(s["y2"])}" '
                         f'stroke="{COLORS["removed"]}" stroke-width="4" '
                         f'stroke-dasharray="7 5" opacity="0.9"/>')
        for s in d["blue_added"]:
            if s["layer"] != layer:
                continue
            parts.append(f'<line x1="{X(s["x1"])}" y1="{Y(s["y1"])}" '
                         f'x2="{X(s["x2"])}" y2="{Y(s["y2"])}" '
                         f'stroke="{COLORS["added"]}" stroke-width="4" opacity="0.95"/>')
        for v in d["blue_via_removed"]:
            parts.append(f'<circle cx="{X(v["x"])}" cy="{Y(v["y"])}" r="10" '
                         f'fill="none" stroke="{COLORS["removed"]}" stroke-width="2" '
                         f'stroke-dasharray="4 3"/>')
        for v in d["blue_via_added"]:
            parts.append(f'<circle cx="{X(v["x"])}" cy="{Y(v["y"])}" r="10" '
                         f'fill="none" stroke="{COLORS["added"]}" stroke-width="2"/>')
        parts.append('</g>')
    parts.append('</svg>')
    return "\n".join(parts)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("before", type=Path)
    ap.add_argument("after", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    require(args.before.is_file() and args.after.is_file(), "PCB not found")
    require(not args.out.exists(), "Use a new output file")
    d = diff(args.before, args.after)
    args.out.write_text(render(d, "P0-Pulse-R2-BLUE · BLUE route diff"), encoding="utf-8")
    print("removed", len(d["blue_removed"]), "added", len(d["blue_added"]),
          "via_removed", len(d["blue_via_removed"]), "via_added", len(d["blue_via_added"]),
          "sha", hashlib.sha256(args.out.read_bytes()).hexdigest()[:16])


if __name__ == "__main__":
    main()
