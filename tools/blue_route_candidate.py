"""Single-net read-only candidate generator for the same-project routing experiment.

Reads a native JLCEDA PCB, enumerates a bounded set of axis/45-degree two-layer
paths for one net between two fixed pins, checks clearance against every other
net's copper, pads and vias, and emits a deterministic ranked candidate table.
Never writes an EDA file. Same input produces the same output.
"""
import argparse
import json
import math
from pathlib import Path

from shapely import LineString, Point
from shapely.prepared import prep

from contest_pins import native, records, attrs, require
from pulse_geometry import pad_shape

MM = 0.0254


def _board(pcb):
    uid, b, fps = native(pcb, "PCB", "FOOTPRINT")
    refs = attrs(b, "Designator")
    fpattr = attrs(b, "Footprint")
    comps = records(b, "COMPONENT")
    return b, fps, refs, fpattr, comps


def _pad_geoms(b, fps, refs, fpattr, comps):
    """Physical copper polygons of every pad: (name, net, layer, geometry)."""
    from shapely.affinity import translate, rotate
    out = []
    for key, row in records(b, "PAD_NET").items():
        _, i, n, pid = json.loads(key)
        ref = refs.get(i, "?")
        pad = fps[fpattr[i]]["PAD", pid]
        c = comps[i]
        g = translate(pad_shape(pad["defaultPad"]), pad["padOffsetX"], pad["padOffsetY"])
        g = translate(rotate(g, pad["padAngle"], origin=(0, 0)), pad["centerX"], pad["centerY"])
        g = translate(rotate(g, c["angle"], origin=(0, 0)), c["x"], c["y"])
        out.append((f"{ref}.{n}", row["padNet"] or "", pad["layerId"], g))
    return out


def _simplify(pts):
    """Drop duplicate and collinear intermediate points; keep deterministic order."""
    out = []
    for p in pts:
        if not out or p != out[-1]:
            out.append(p)
    i = 1
    while i < len(out) - 1:
        a, b, c = out[i - 1], out[i], out[i + 1]
        v1 = (b[0] - a[0], b[1] - a[1])
        v2 = (c[0] - b[0], c[1] - b[1])
        if v1[0] * v2[1] == v1[1] * v2[0] and v1[0] * v2[0] + v1[1] * v2[1] >= 0:
            out.pop(i)
        else:
            i += 1
    return out


def _connect(p, q, mode):
    """Axis or 45-degree connection; returns an ordered point list."""
    x1, y1 = p
    x2, y2 = q
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return [p]
    if mode == 0:  # horizontal then vertical
        pts = [(x1, y1), (x2, y1), (x2, y2)]
    elif mode == 1:  # vertical then horizontal
        pts = [(x1, y1), (x1, y2), (x2, y2)]
    else:  # diagonal first (2) or last (3)
        d = min(abs(dx), abs(dy))
        sx = 1 if dx > 0 else -1
        sy = 1 if dy > 0 else -1
        if mode == 2:
            mid = (x1 + sx * d, y1 + sy * d)
            pts = [(x1, y1), mid, (x2, y2)]
        else:
            mid = (x2 - sx * d, y2 - sy * d)
            pts = [(x1, y1), mid, (x2, y2)]
    return _simplify(pts)


def _length(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def _obstacles(b, fps, refs, fpattr, comps, net, width, clearance, via_d):
    """Pre-expanded geometries per layer, for traces and for via sites.

    A via is wider than a trace, so its clearance must be expanded by the via
    radius, not the trace radius. Both radii are kept separate deliberately.
    """
    line = {1: [], 2: []}
    pad = {1: [], 2: []}
    line_via = {1: [], 2: []}
    pad_via = {1: [], 2: []}
    via = []
    for _, v in records(b, "LINE").items():
        if v.get("netName") == net or v["layerId"] not in (1, 2):
            continue
        ln = LineString([(v["startX"], v["startY"]), (v["endX"], v["endY"])])
        line[v["layerId"]].append(prep(ln.buffer(
            v["width"] / 2.0 + clearance + width / 2.0, cap_style=2)))
        line_via[v["layerId"]].append(prep(ln.buffer(
            v["width"] / 2.0 + clearance + via_d / 2.0, cap_style=2)))
    for _, n, layer, g in _pad_geoms(b, fps, refs, fpattr, comps):
        if n == net or layer not in (1, 2):
            continue
        pad[layer].append(prep(g.buffer(clearance + width / 2.0)))
        pad_via[layer].append(prep(g.buffer(clearance + via_d / 2.0)))
    for _, v in records(b, "VIA").items():
        if v.get("netName") == net:
            continue
        p = Point(v["centerX"], v["centerY"])
        via.append(prep(p.buffer(
            v["viaDiameter"] / 2.0 + clearance + width / 2.0)))
    via_site = [prep(Point(v["centerX"], v["centerY"]).buffer(
        v["viaDiameter"] / 2.0 + clearance + via_d / 2.0))
        for _, v in records(b, "VIA").items() if v.get("netName") != net]
    return dict(line=line, pad=pad, line_via=line_via, pad_via=pad_via,
                via=via, via_site=via_site)


def _segment_ok(pts, layer, obs):
    """Check a polyline's centerline against other-net copper on one layer."""
    for a, b in zip(pts, pts[1:]):
        seg = LineString([a, b])
        if any(g.intersects(seg) for g in obs["line"][layer]):
            return False, "异网走线"
        if any(g.intersects(seg) for g in obs["pad"][layer]):
            return False, "异网焊盘"
        if any(g.intersects(seg) for g in obs["via"]):
            return False, "异网过孔"
    return True, ""


def _via_ok(pt, obs):
    """A via spans both layers, so both layers' traces and pads must be clear."""
    p = Point(pt)
    for layer in (1, 2):
        if any(g.intersects(p) for g in obs["line_via"][layer]):
            return False
        if any(g.intersects(p) for g in obs["pad_via"][layer]):
            return False
    return not any(g.intersects(p) for g in obs["via_site"])


def generate(pcb, config):
    b, fps, refs, fpattr, comps = _board(pcb)
    net = config["net"]
    a, z = config["pin_a"], config["pin_b"]
    width = float(config.get("width_mil", 10))
    clearance = float(config.get("clearance_mil", 6))
    via_d = float(config.get("via_diameter_mil", 24))
    vias = int(config.get("via_budget", 2))
    require(vias == 2, "This generator supports the two-via topology only")

    pads = _pad_geoms(b, fps, refs, fpattr, comps)
    centers = {name: (g.centroid.x, g.centroid.y) for name, _, _, g in pads}
    nets = {name: n for name, n, _, _ in pads}
    require(a in centers and z in centers, "Endpoint pin not found")
    require(nets[a] == net and nets[z] == net, "Endpoint net mismatch")
    start, end = centers[a], centers[z]
    # Align to the original route's integer grid, matching the documented endpoints.
    start = (round(start[0]), round(start[1]))
    end = (round(end[0]), round(end[1]))

    obs = _obstacles(b, fps, refs, fpattr, comps, net, width, clearance, via_d)
    candidates = []
    seen = set()
    for v1 in config["via1_candidates"]:
        v1 = tuple(v1)
        if not _via_ok(v1, obs):
            continue
        for v2 in config["via2_candidates"]:
            v2 = tuple(v2)
            if not _via_ok(v2, obs):
                continue
            for m1 in config["modes"]:
                s1 = _connect(start, v1, m1)
                if len(s1) < 2:
                    continue
                if not _segment_ok(s1, 1, obs)[0]:
                    continue
                for m2 in config["modes"]:
                    s2 = _connect(v1, v2, m2)
                    if len(s2) < 2:
                        continue
                    if not _segment_ok(s2, 2, obs)[0]:
                        continue
                    for m3 in config["modes"]:
                        s3 = _connect(v2, end, m3)
                        if len(s3) < 2:
                            continue
                        if not _segment_ok(s3, 1, obs)[0]:
                            continue
                        key = (tuple(s1), tuple(s2), tuple(s3))
                        if key in seen:
                            continue
                        seen.add(key)
                        total = _length(s1) + _length(s2) + _length(s3)
                        candidates.append(dict(
                            via1=list(v1), via2=list(v2),
                            top_in=[list(p) for p in s1],
                            bottom=[list(p) for p in s2],
                            top_out=[list(p) for p in s3],
                            length_mm=round(total * MM, 6),
                            vias=2,
                        ))
    # Stable ordering: length, via count, then coordinate tuple.
    candidates.sort(key=lambda c: (c["length_mm"], c["vias"],
                                   c["via1"], c["via2"],
                                   c["top_in"], c["bottom"], c["top_out"]))
    return dict(
        net=net, pins=[a, z], endpoints=[list(start), list(end)],
        width_mil=width, clearance_mil=clearance, via_diameter_mil=via_d,
        via_budget=vias, modes=config["modes"],
        candidate_count=len(candidates), candidates=candidates,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pcb", type=Path)
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    require(args.pcb.is_file(), "PCB not found")
    require(args.config.is_file(), "Config not found")
    require(not args.out.exists(), "Output must be a new file")
    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    result = generate(args.pcb, cfg)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("candidates", result["candidate_count"],
          "best", result["candidates"][0]["length_mm"] if result["candidates"] else None)


if __name__ == "__main__":
    main()
