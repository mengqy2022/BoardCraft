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
    Line ends are ROUND (cap_style=1): a flat cap lets a candidate terminate
    inside the forbidden radius of an obstacle endpoint.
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
            v["width"] / 2.0 + clearance + width / 2.0, cap_style=1)))
        line_via[v["layerId"]].append(prep(ln.buffer(
            v["width"] / 2.0 + clearance + via_d / 2.0, cap_style=1)))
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


def _raw_copper(b, fps, refs, fpattr, comps, net):
    """Unbuffered foreign copper by layer: (layer, net, geometry, radius_mil).

    Used to measure the ACTUAL edge-to-edge clearance of a route, instead of
    reusing the binary pass/fail expansion. Pad polygons carry radius 0.
    """
    out = []
    for _, v in records(b, "LINE").items():
        n = v.get("netName") or ""
        if n == net or v["layerId"] not in (1, 2):
            continue
        out.append((v["layerId"], n, LineString([
            (v["startX"], v["startY"]), (v["endX"], v["endY"])]), v["width"] / 2.0))
    for _, n, layer, g in _pad_geoms(b, fps, refs, fpattr, comps):
        if n == net or layer not in (1, 2):
            continue
        out.append((layer, n, g, 0.0))
    for _, v in records(b, "VIA").items():
        if v.get("netName") == net:
            continue
        out.append((1, v.get("netName") or "",
                    Point(v["centerX"], v["centerY"]), v["viaDiameter"] / 2.0))
        out.append((2, v.get("netName") or "",
                    Point(v["centerX"], v["centerY"]), v["viaDiameter"] / 2.0))
    return out


def _pieces(candidate):
    """Route copper as (layers, geometry, radius_mil), with ROUND line ends."""
    pieces = []
    if "segments" in candidate:
        for layer, a, b in candidate["segments"]:
            pieces.append(((layer,), LineString([tuple(a), tuple(b)]),
                           candidate["width_mil"] / 2.0))
    else:
        for layer, key in ((1, "top_in"), (2, "bottom"), (1, "top_out")):
            for a, b in zip(candidate[key], candidate[key][1:]):
                pieces.append(((layer,), LineString([tuple(a), tuple(b)]),
                               candidate["width_mil"] / 2.0))
    for pt in (candidate["via1"], candidate["via2"]):
        pieces.append(((1, 2), Point(tuple(pt)), candidate["via_diameter_mil"] / 2.0))
    return pieces


def _gap_metrics(candidate, raw):
    """Minimum edge clearance overall and per foreign net, in mil."""
    best = float("inf")
    per_net = {}
    for layers, geom, radius in _pieces(candidate):
        for layer, net, other, other_r in raw:
            if layer not in layers:
                continue
            gap = geom.distance(other) - radius - other_r
            if gap < best:
                best = gap
            if gap < per_net.get(net, float("inf")):
                per_net[net] = gap
    return round(max(best, 0.0), 6), {k: round(max(v, 0.0), 6) for k, v in per_net.items()}


def _baseline_route(b):
    """Original BLUE route as a candidate-shaped dict for gap comparison."""
    lines = [v for v in records(b, "LINE").values() if v.get("netName") == "BLUE"]
    vias = [v for v in records(b, "VIA").values() if v.get("netName") == "BLUE"]
    require(len(vias) == 2, "Baseline BLUE route must have two vias")
    segs = [(v["layerId"], (v["startX"], v["startY"]),
             (v["endX"], v["endY"])) for v in lines]
    v1, v2 = sorted(vias, key=lambda v: (v["centerX"], v["centerY"]))
    return dict(width_mil=lines[0]["width"], via_diameter_mil=v1["viaDiameter"],
                segments=segs,
                via1=[v1["centerX"], v1["centerY"]],
                via2=[v2["centerX"], v2["centerY"]])


def _via_on_pad(b, candidate, fps, refs, fpattr, comps, hole_d):
    """True when a via drill opening sits on ANY pad copper, including same net.

    Drilling through a pad is a fabrication/assembly defect even when the net
    matches; this check is deliberately independent of the clearance check.
    """
    pads = _pad_geoms(b, fps, refs, fpattr, comps)
    for pt in (candidate["via1"], candidate["via2"]):
        p = Point(tuple(pt))
        for _, _, _, g in pads:
            if g.contains(p) or g.distance(p) < hole_d / 2.0:
                return True
    return False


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
    raw = _raw_copper(b, fps, refs, fpattr, comps, net)
    baseline = _baseline_route(b)
    base_gap, base_per_net = _gap_metrics(baseline, raw)
    hole_d = float(config.get("hole_mil", 12))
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
                        cand = dict(
                            via1=list(v1), via2=list(v2),
                            top_in=[list(p) for p in s1],
                            bottom=[list(p) for p in s2],
                            top_out=[list(p) for p in s3],
                            length_mm=round(total * MM, 6),
                            vias=2, width_mil=width, via_diameter_mil=via_d,
                        )
                        # Edge-to-edge clearance uses round line ends and full
                        # via annular rings. A shorter route is not a candidate
                        # if it gives up any existing neighbour clearance.
                        gap, per_net = _gap_metrics(cand, raw)
                        eps = 0.001
                        degrading = gap < base_gap - eps or any(
                            per_net.get(n, float("inf")) < v - eps
                            for n, v in base_per_net.items() if v < 80.0)
                        cand["min_gap_mil"] = gap
                        cand["per_net_gap_mil"] = per_net
                        cand["clearance_non_degrading"] = not degrading
                        cand["via_on_pad"] = _via_on_pad(
                            b, cand, fps, refs, fpattr, comps, hole_d)
                        candidates.append(cand)
    # Clearance non-degradation is a hard gate, not a tie-break: a shorter
    # route with a smaller minimum gap is rejected before ranking.
    candidates = [c for c in candidates
                  if c["clearance_non_degrading"] and not c["via_on_pad"]]
    # Stable ordering: length, via count, then coordinate tuple.
    candidates.sort(key=lambda c: (c["length_mm"], c["vias"],
                                   c["via1"], c["via2"],
                                   c["top_in"], c["bottom"], c["top_out"]))
    return dict(
        net=net, pins=[a, z], endpoints=[list(start), list(end)],
        width_mil=width, clearance_mil=clearance, via_diameter_mil=via_d,
        hole_mil=hole_d, via_budget=vias, modes=config["modes"],
        baseline_min_gap_mil=base_gap,
        baseline_per_net_gap_mil=base_per_net,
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
