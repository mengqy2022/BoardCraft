"""Feature-level consistency between a saved native PCB and its exported GBL.

P0.3-03 hardening: the previous gate compared the *total* D03 flash count
against the via count and endpoint coverage.  A deleted via flash, a shifted
via, a changed track width or a broken track middle all still passed because
those totals were unchanged.  This version parses the exporter's labelled
sections (Pad / Via / Track / Copper) and checks each feature individually:

* vias  - by centre coordinate AND diameter, against the native VIA records,
          and their drill holes against the through-via drill file;
* pads  - by centre coordinate AND aperture, kept separate from vias;
* tracks- by actual segment endpoints AND width, against native bottom LINEs;
* copper- region G36/G37 pairing is retained (area/shape is out of scope).

This is a design-data consistency gate, not fabrication sign-off.  It never
writes the source project.  When a drill file is unavailable the hole check is
reported as "pending" rather than assumed to pass.
"""
import argparse
import hashlib
import json
import math
import re
import zipfile
from pathlib import Path

from contest_pins import attrs, native, records, require

MM_TO_MIL = 1000.0 / 25.4
TOL_MIL = 0.2
TOL_DIA_MIL = 0.3

SECTIONS = ("Copper", "TearDrop", "Pad", "Via", "Track")


def _sections(text):
    """Split the labelled G04 sections produced by the JLCEDA exporter."""
    out = {}
    for name in SECTIONS:
        tag = f"G04 {name} "
        if tag + "Start*" not in text or tag + "End*" not in text:
            continue
        out[name] = text.split(tag + "Start*", 1)[1].split(tag + "End*", 1)[0]
    return out


def _apertures(text):
    """All apertures keyed by D-number: (shape, w_mm, h_mm).

    shape is C (circle), O (oblong/oval) or R (rectangle).  Keeping the shape
    and both dimensions lets the pad check compare form as well as size; a
    circle, an oval and a rectangle of the same diameter are not interchangeable.
    """
    out = {}
    for d, shape, dims in re.findall(r"%ADD(\d+)([COR]),([^*]+)\*%", text):
        parts = dims.split("X")
        w = float(parts[0])
        h = float(parts[1]) if len(parts) > 1 else w
        out[d] = (shape, w, h)
    return out


def _aperture_mil(ap, apertures):
    """Return (shape, w_mil, h_mil) for a D-number, or None if undefined."""
    spec = apertures.get(ap)
    if not spec:
        return None
    shape, w, h = spec
    return (shape, round(w * MM_TO_MIL, 4), round(h * MM_TO_MIL, 4))


def _flash_events(section, apertures):
    """Parse D03 flashes: (x_mil, y_mil, shape, w_mil, h_mil, aperture_id)."""
    events = []
    ap = None
    if not section:
        return events
    for line in section.splitlines():
        s = line.strip()
        m = re.fullmatch(r"G54D(\d+)\*", s)
        if m:
            ap = m.group(1)
            continue
        m = re.search(r"X(-?\d+)Y(-?\d+)D03\*", s)
        if m:
            x = int(m.group(1)) / 100000.0 * MM_TO_MIL
            y = int(m.group(2)) / 100000.0 * MM_TO_MIL
            spec = _aperture_mil(ap, apertures)
            events.append((round(x, 4), round(y, 4),
                           spec[0] if spec else None,
                           spec[1] if spec else None,
                           spec[2] if spec else None, ap))
    return events


def _track_segments(section, apertures):
    """Parse D02 (pen-up move) + D01 (draw) into real segments (x1,y1,x2,y2,width_mil,ap)."""
    segs = []
    ap = None
    start = None
    if not section:
        return segs
    for line in section.splitlines():
        s = line.strip()
        m = re.fullmatch(r"G54D(\d+)\*", s)
        if m:
            ap = m.group(1)
            continue
        m = re.search(r"X(-?\d+)Y(-?\d+)D(0[12])\*", s)
        if not m:
            continue
        x = int(m.group(1)) / 100000.0 * MM_TO_MIL
        y = int(m.group(2)) / 100000.0 * MM_TO_MIL
        spec = _aperture_mil(ap, apertures)
        width = spec[1] if spec and spec[0] == "C" else None
        if m.group(3) == "02":
            start = (round(x, 4), round(y, 4))
        elif start is not None:
            segs.append((start[0], start[1], round(x, 4), round(y, 4), width, ap))
            start = (round(x, 4), round(y, 4))
    return segs


def _drill_vias(z):
    """Return drill coordinates in mil and the via drill diameter in mil."""
    names = z.namelist()
    drill = [n for n in names if n.endswith("PTH_Through_Via.DRL")]
    if len(drill) != 1:
        return None, None, "missing via drill file"
    text = z.read(drill[0]).decode("ascii")
    tools = {t: float(mm) * MM_TO_MIL for t, mm in re.findall(r"T(\d+)C([\d.]+)", text)}
    coords = [(round(float(x) * MM_TO_MIL, 4), round(float(y) * MM_TO_MIL, 4))
              for x, y in re.findall(r"X(-?[\d.]+)Y(-?[\d.]+)", text)]
    # The via drill file in this exporter uses a single tool T01.
    diameters = set(round(v, 4) for v in tools.values())
    dia = next(iter(diameters)) if len(diameters) == 1 else None
    return coords, dia, None


def _match(items, keys, tol, key_index=(0, 1)):
    """One-to-one greedy match of feature tuples to expected coordinate keys."""
    remaining = list(keys)
    unmatched = []
    for item in items:
        pt = tuple(item[i] for i in key_index)
        hit = next((k for k in remaining
                    if abs(pt[0] - k[0]) <= tol and abs(pt[1] - k[1]) <= tol), None)
        if hit is None:
            unmatched.append(item)
        else:
            remaining.remove(hit)
    return unmatched, remaining


def _match_pads(flashes, expected, pos_tol, size_tol):
    """One-to-one pad match by centre, then aperture shape + both dimensions.

    flashes: (x, y, shape, w, h, ap); expected: (x, y, shape, w, h).
    Returns (extra, missing, shape_bad) where shape_bad lists flashes whose
    centre matched a native pad but whose form or size disagreed.
    """
    remaining = list(expected)
    extra, shape_bad = [], []
    for flash in flashes:
        x, y, shape, w, h, ap = flash
        hit = next((e for e in remaining
                    if abs(x - e[0]) <= pos_tol and abs(y - e[1]) <= pos_tol), None)
        if hit is None:
            extra.append(list(flash))
            continue
        remaining.remove(hit)
        # hit = (x, y, exp_shape, exp_w, exp_h)
        bad = False
        if shape is None or hit[2] is None or shape != hit[2]:
            bad = True
        elif w is None or h is None or abs(w - hit[3]) > size_tol or abs(h - hit[4]) > size_tol:
            bad = True
        if bad:
            shape_bad.append(dict(flash=[x, y, shape, w, h, ap],
                                  expected=[hit[0], hit[1], hit[2], hit[3], hit[4]]))
    return extra, remaining, shape_bad


def _pad_world(c, p):
    """World coordinate of a footprint pad (same transform as the rebuild tool)."""
    a = math.radians(c.get("angle", c.get("rotation", 0)))
    x = -p["centerX"] if c.get("isMirror") else p["centerX"]
    y = p["centerY"]
    return (round(c["x"] + x * math.cos(a) - y * math.sin(a), 4),
            round(c["y"] + x * math.sin(a) + y * math.cos(a), 4))


def _pad_spec(default_pad):
    """Map a native defaultPad to the exporter's (shape, w_mil, h_mil).

    Native ELLIPSE with equal sides is emitted as a circle (C); OVAL as an
    oblong (O); RECT as a rectangle (R).  Sizes are already in mil.
    """
    if not isinstance(default_pad, dict):
        return None
    ptype = default_pad.get("padType")
    w = float(default_pad.get("width", 0))
    h = float(default_pad.get("height", 0))
    if not w or not h:
        return None
    if ptype == "RECT":
        return ("R", round(w, 4), round(h, 4))
    if ptype == "OVAL":
        return ("O", round(min(w, h), 4), round(max(w, h), 4))
    # ELLIPSE / ROUND: equal sides -> circle; otherwise oblong.
    if abs(w - h) <= 0.5:
        return ("C", round(w, 4), round(w, 4))
    return ("O", round(min(w, h), 4), round(max(w, h), 4))


def _bottom_pads(board, libs):
    """Bottom-layer pads as (x, y, shape, w_mil, h_mil) specs.

    Layer 12 is the bottom copper layer in this exporter.  Through-hole
    mounting pads are native PAD records; SMD pads are footprint PAD entries
    referenced by PAD_NET.  Each carries its expected aperture form and size.
    """
    pts = []
    for v in records(board, "PAD").values():
        if v.get("layerId") == 12:
            spec = _pad_spec(v.get("defaultPad"))
            pts.append((round(v["centerX"], 4), round(v["centerY"], 4),
                        spec[0] if spec else None, spec[1] if spec else None,
                        spec[2] if spec else None))
    comps = records(board, "COMPONENT")
    fps = attrs(board, "Footprint")
    for key in records(board, "PAD_NET"):
        parts = json.loads(key)
        cid, pid = parts[1], parts[3]
        c = comps.get(cid)
        fid = fps.get(cid)
        p = libs.get(fid, {}).get(("PAD", pid)) if fid else None
        if not c or not p or p.get("layerId") != 12:
            continue
        x, y = _pad_world(c, p)
        spec = _pad_spec(p.get("defaultPad"))
        pts.append((round(x, 4), round(y, 4),
                    spec[0] if spec else None, spec[1] if spec else None,
                    spec[2] if spec else None))
    return pts


def _region_counts(section):
    return (section.count("G36*"), section.count("G37*")) if section else (0, 0)


def _seg_matches(seg, v):
    """A Gerber Track segment equals a native LINE (endpoints + width)."""
    x1, y1, x2, y2, width, _ = seg
    want = (v["startX"], v["startY"], v["endX"], v["endY"], float(v["width"]))
    if width is None or abs(width - want[4]) > TOL_DIA_MIL:
        return False
    direct = (abs(x1 - want[0]) <= TOL_MIL and abs(y1 - want[1]) <= TOL_MIL
              and abs(x2 - want[2]) <= TOL_MIL and abs(y2 - want[3]) <= TOL_MIL)
    reverse = (abs(x1 - want[2]) <= TOL_MIL and abs(y1 - want[3]) <= TOL_MIL
               and abs(x2 - want[0]) <= TOL_MIL and abs(y2 - want[1]) <= TOL_MIL)
    return direct or reverse


def gerber(path):
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None, "Invalid Gerber ZIP")
        names = z.namelist()
        layer = [n for n in names if n.endswith(".GBL")]
        require(len(layer) == 1, "Expected one GBL layer")
        text = z.read(layer[0]).decode("ascii").replace("\r", "")
        drill_coords, drill_dia, drill_note = _drill_vias(z)
    ap = _apertures(text)
    sec = _sections(text)
    return dict(entries=names, text=text, apertures=ap, sections=sec,
                pad_flashes=_flash_events(sec.get("Pad"), ap),
                via_flashes=_flash_events(sec.get("Via"), ap),
                tracks=_track_segments(sec.get("Track"), ap),
                drill_coords=drill_coords, drill_dia=drill_dia, drill_note=drill_note,
                regions=(text.count("G36*"), text.count("G37*")),
                sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())


def check(pcb, gerber_zip):
    _, board, libs = native(Path(pcb), "PCB", "FOOTPRINT")
    lines = [v for v in records(board, "LINE").values() if v.get("layerId") == 2]
    vias = list(records(board, "VIA").values())
    g = gerber(gerber_zip)

    failures = []
    pending = []

    # --- vias: centre + diameter, one-to-one against native VIA records ---
    via_keys = [(v["centerX"], v["centerY"]) for v in vias]
    via_extra, via_missing = _match(g["via_flashes"], via_keys, TOL_MIL)
    if via_extra or via_missing or len(g["via_flashes"]) != len(vias):
        failures.append("via_flash_mismatch")
    dia_bad = []
    for flash in g["via_flashes"]:
        x, y, shape, w, h, ap = flash
        if shape != "C" or w is None:
            dia_bad.append([x, y, "non-circular", ap])
            continue
        near = [v for v in vias if abs(v["centerX"] - x) <= TOL_MIL
                and abs(v["centerY"] - y) <= TOL_MIL]
        if not near or not any(abs(v["viaDiameter"] - w) <= TOL_DIA_MIL for v in near):
            dia_bad.append([x, y, w])
    if dia_bad:
        failures.append("via_diameter_mismatch")

    # --- hole openings: drill file centres + drill diameter ---
    drill_extra, drill_missing = [], []
    if g["drill_note"]:
        # A missing drill file is missing evidence, not a clean pass.
        failures.append("via_drill_missing")
        pending.append("via_drill:" + g["drill_note"])
    else:
        drill_extra, drill_missing = _match(
            [(x, y) for x, y in (g["drill_coords"] or [])], via_keys, TOL_MIL)
        if drill_extra or drill_missing or len(g["drill_coords"] or []) != len(vias):
            failures.append("via_drill_position_mismatch")
        expected_drill = {round(v["holeDiameter"], 4) for v in vias if v.get("holeDiameter")}
        if g["drill_dia"] is None or (expected_drill and
                                      all(abs(g["drill_dia"] - d) > TOL_DIA_MIL for d in expected_drill)):
            failures.append("via_drill_diameter_mismatch")

    # --- pads: centre + aperture shape + size, one-to-one in both directions ---
    expected_pads = _bottom_pads(board, libs)
    pad_extra, pad_missing, pad_shape_bad = _match_pads(
        g["pad_flashes"], expected_pads, 0.4, TOL_DIA_MIL)
    if pad_extra or pad_missing or len(g["pad_flashes"]) != len(expected_pads):
        failures.append("pad_flash_mismatch")
    if pad_shape_bad:
        failures.append("pad_aperture_mismatch")

    # --- tracks: real segments by endpoints + width, not endpoint coverage ---
    track_bad = []
    for v in lines:
        want = (v["startX"], v["startY"], v["endX"], v["endY"], float(v["width"]))
        hit = False
        for (x1, y1, x2, y2, width, ap) in g["tracks"]:
            if width is None:
                continue
            direct = (abs(x1 - want[0]) <= TOL_MIL and abs(y1 - want[1]) <= TOL_MIL
                      and abs(x2 - want[2]) <= TOL_MIL and abs(y2 - want[3]) <= TOL_MIL
                      and abs(width - want[4]) <= TOL_DIA_MIL)
            reverse = (abs(x1 - want[2]) <= TOL_MIL and abs(y1 - want[3]) <= TOL_MIL
                       and abs(x2 - want[0]) <= TOL_MIL and abs(y2 - want[1]) <= TOL_MIL
                       and abs(width - want[4]) <= TOL_DIA_MIL)
            if direct or reverse:
                hit = True
                break
        if not hit:
            track_bad.append([want[0], want[1], want[2], want[3], want[4]])
    if track_bad:
        failures.append("track_segment_or_width_mismatch")

    # reverse direction: every Gerber segment must belong to a native LINE.
    remaining = list(lines)
    extra_tracks = []
    for seg in g["tracks"]:
        hit = next((v for v in remaining if _seg_matches(seg, v)), None)
        if hit is None:
            extra_tracks.append(list(seg[:5]))
        else:
            remaining.remove(hit)
    if extra_tracks:
        failures.append("track_extra_segment")

    # --- copper regions: count must match native bottom-layer objects ---
    pours = [v for v in records(board, "POUR").values() if v.get("layerId") == 2]
    tears = [v for v in records(board, "TEARDROP").values() if v.get("layerId") == 2]
    c36, c37 = _region_counts(g["sections"].get("Copper"))
    t36, t37 = _region_counts(g["sections"].get("TearDrop"))
    if g["regions"][0] != g["regions"][1] or g["regions"][0] == 0:
        failures.append("copper_region_pair_mismatch")
    if c36 != len(pours) or c37 != len(pours) or c36 == 0:
        failures.append("copper_region_count_mismatch")
    if t36 != len(tears) or t37 != len(tears):
        failures.append("teardrop_region_count_mismatch")

    result = dict(
        method="saved native PCB vs exported GBL labelled Pad/Via/Track/Copper sections + via drill; mil",
        pcb_sha256=hashlib.sha256(Path(pcb).read_bytes()).hexdigest(),
        gerber_sha256=g["sha256"],
        gerber_entries=g["entries"],
        bottom_lines=len(lines),
        via_count=len(vias),
        gerber_via_flashes=len(g["via_flashes"]),
        drill_via_holes=len(g["drill_coords"] or []),
        via_diameter_mil=sorted({round(v["viaDiameter"], 4) for v in vias}),
        via_drill_diameter_mil=g["drill_dia"],
        gerber_pad_flashes=len(g["pad_flashes"]),
        native_bottom_pads=len(expected_pads),
        pad_extra=pad_extra, pad_missing=pad_missing, pad_shape_bad=pad_shape_bad,
        gerber_track_segments=len(g["tracks"]),
        region_pairs=list(g["regions"]),
        copper_regions=[c36, c37], teardrop_regions=[t36, t37],
        native_bottom_pours=len(pours), native_bottom_teardrops=len(tears),
        via_extra=via_extra, via_missing=via_missing, via_diameter_bad=dia_bad,
        drill_extra=drill_extra, drill_missing=drill_missing,
        bad_tracks=track_bad, extra_tracks=extra_tracks,
        failures=failures,
        pending=pending,
        pass_gate=not failures,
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
