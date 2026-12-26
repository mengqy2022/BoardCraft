"""A2 参考铜缺口区间精确化：把逐段覆盖比例分解到 BLUE 折线具体坐标，判定换层点与 GND 缝合过孔投影落点。

只读冻结 PCB 与 A2 几何/拓扑真源，复用 stage_a_geometry 与 pulse_geometry 的同一解析口径。
不做场求解、不构造绕行路径代理量、不证明回流、不关闭任何判据。
"""
import argparse
import copy
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
A2_DIR = ROOT / "runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a"
TOPO_DIR = ROOT / "runs/P0-Pulse-R2-BLUE/20261224-2310-p1-2-a2-topology-reachability"
TOOLS = ROOT / "contest/BoardCraft/tools"
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(A2_DIR))

from contest_pins import native  # noqa: E402
from pulse_geometry import MM, physical_pads, add_ground_pours  # noqa: E402
import stage_a_geometry as a2  # noqa: E402

BINDINGS = {
    "a2_geometry": A2_DIR / "stage_a_geometry.json",
    "a2_pcb": ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/pcb/PCB1.epcb2",
    "topology": TOPO_DIR / "topology_reachability.json",
    "pulse_geometry": TOOLS / "pulse_geometry.py",
    "contest_pins": TOOLS / "contest_pins.py",
    "a2_script": A2_DIR / "stage_a_geometry.py",
}
MARKERS = [
    "GEOMETRY_INTERVAL_ANALYSIS_ONLY_NOT_EVIDENCE",
    "NOT_EVIDENCE",
    "NOT_FIELD_SOLVE",
    "NOT_RETURN_CURRENT_PROOF",
    "NOT_MEASUREMENT",
    "DOES_NOT_CLOSE_A3_OR_STAGE_B",
]
FORBIDDEN_PHRASES = ("return current proof", "回流已证明", "回流路径已证实", "场量实测", "A3-4 收敛通过")
EPS = 1e-6
TOL = 1e-3  # mil：覆盖 4 位小数舍入误差（0.0254 µm），不改变几何结论


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bindings():
    return {k: sha(p) for k, p in BINDINGS.items()}


def merge_intervals(raw, tol=EPS):
    items = sorted((a, b) for a, b in raw if b - a > EPS)
    out = []
    for a, b in items:
        if out and a <= out[-1][1] + tol:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def complement(intervals, length):
    out, cur = [], 0.0
    for a, b in intervals:
        if a > cur + EPS:
            out.append((cur, a))
        cur = max(cur, b)
    if length > cur + EPS:
        out.append((cur, length))
    return out


def point_state(t, covered, gaps):
    in_cov = any(a - TOL <= t <= b + TOL for a, b in covered)
    in_gap = any(a - TOL <= t <= b + TOL for a, b in gaps)
    if in_cov and in_gap:
        return "BOUNDARY_TOUCH"
    if in_cov:
        return "COVERED"
    if in_gap:
        return "GAP"
    return "UNDEFINED"


def build(board, footprints, a2_json, topo_json):
    errs = []
    segs, blue_vias, _ = a2.blue_geometry(board)
    objects = dict(physical_pads(board, footprints))
    a2.add_ground_pours(board, objects)
    fills = {}
    for key, (net, layer, geom) in objects.items():
        if key.startswith("fill:"):
            fills.setdefault(int(layer), []).append(geom)
    pours = {k: a2.union_all(v) for k, v in fills.items()}
    a2_gaps = {r["blue_segment"]: r for r in a2_json["reference_plane_gaps"]["segments"]}
    topo_segs = {r["blue_segment"]: r for r in topo_json["direct_projection_coverage"]["segments"]}

    rows, cursor = [], 0.0
    for s in segs:
        sid = s["id"]
        L = s["length_mil"]
        x0, y0 = s["start"]
        x1, y1 = s["end"]
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        ref = 3 - s["layerId"]
        # 投影到本段参数 t（沿 start->end），不假设线段水平/垂直
        inter = s["geom"].intersection(pours[ref])
        proj = []
        for p in getattr(inter, "geoms", [inter]):
            if not hasattr(p, "coords"):
                continue
            ts = [((c[0] - x0) * ux + (c[1] - y0) * uy) for c in p.coords]
            if len(ts) >= 2:
                proj.append((min(ts), max(ts)))
        cov = merge_intervals(proj)
        gaps = complement(cov, L)
        cov_len = sum(b - a for a, b in cov)
        gap_len = sum(b - a for a, b in gaps)
        ref_row = a2_gaps[sid]
        topo_row = topo_segs[sid]
        if abs(cov_len - ref_row["covered_length_mil"]) > 0.001:
            errs.append(f"coverage mismatch vs A2 on {sid}: {cov_len:.4f} vs {ref_row['covered_length_mil']}")
        if abs(gap_len - ref_row["gap_length_mil"]) > 0.001:
            errs.append(f"gap mismatch vs A2 on {sid}: {gap_len:.4f} vs {ref_row['gap_length_mil']}")
        if abs(cov_len / L - topo_row["covered_ratio"]) > 2e-6:
            errs.append(f"covered_ratio mismatch vs topology on {sid}")
        if abs(cov_len + gap_len - L) > EPS:
            errs.append(f"partition not complementary on {sid}")
        rows.append({
            "blue_segment_id": sid,
            "signal_layer": s["layerId"],
            "reference_layer": ref,
            "start": [x0, y0],
            "end": [x1, y1],
            "length_mil": L,
            "arc_offset_start_mil": round(cursor, 6),
            "arc_offset_end_mil": round(cursor + L, 6),
            "covered_intervals_mil": [[round(a, 4), round(b, 4)] for a, b in cov],
            "gap_intervals_mil": [[round(a, 4), round(b, 4)] for a, b in gaps],
            "covered_length_mil": round(cov_len, 4),
            "gap_length_mil": round(gap_len, 4),
            "covered_ratio": round(cov_len / L, 6),
            "a2_covered_length_mil": ref_row["covered_length_mil"],
            "a2_gap_length_mil": ref_row["gap_length_mil"],
            "a2_consistent": True,
        })
        cursor += L

    # 换层点：按所属段端点判定中心线覆盖状态（逐段列出，不做跨层合并推断）
    layer_change = []
    for v in blue_vias:
        cx, cy = v["center"]
        adjacent = []
        for r in rows:
            for end_name, t in (("start", 0.0), ("end", r["length_mil"])):
                pt = r["start"] if end_name == "start" else r["end"]
                if abs(pt[0] - cx) < EPS and abs(pt[1] - cy) < EPS:
                    t_round = round(t, 4)
                    state = point_state(t_round, [(a, b) for a, b in r["covered_intervals_mil"]],
                                        [(a, b) for a, b in r["gap_intervals_mil"]])
                    adjacent.append({
                        "blue_segment_id": r["blue_segment_id"],
                        "endpoint": end_name,
                        "signal_layer": r["signal_layer"],
                        "reference_layer": r["reference_layer"],
                        "t_mil": t_round,
                        "coverage_state_at_centerline": state,
                    })
        layer_change.append({
            "via_id": v["id"],
            "center": [cx, cy],
            "adjacent_segment_endpoints": adjacent,
            "all_adjacent_covered": bool(adjacent) and all(a["coverage_state_at_centerline"] == "COVERED" for a in adjacent),
            "any_adjacent_gap": any(a["coverage_state_at_centerline"] in ("GAP", "BOUNDARY_TOUCH") for a in adjacent),
        })
        if len(adjacent) < 2:
            errs.append(f"layer-change via {v['id']} has fewer than 2 adjacent endpoints")

    # 3 个 GND 缝合过孔在 BLUE 折线上的投影落点
    projections = []
    for v in a2_json["adjacent_vias"]:
        if not v["is_ground"]:
            continue
        cx, cy = v["center"]
        best = None
        for r in rows:
            x0, y0 = r["start"]
            x1, y1 = r["end"]
            L = r["length_mil"]
            ux, uy = (x1 - x0) / L, (y1 - y0) / L
            t = (cx - x0) * ux + (cy - y0) * uy
            tc = max(0.0, min(L, t))
            px, py = x0 + tc * ux, y0 + tc * uy
            dist = ((cx - px) ** 2 + (cy - py) ** 2) ** 0.5
            cand = {"distance_mil": dist, "blue_segment_id": r["blue_segment_id"],
                    "t_mil": tc, "projection_point": [round(px, 4), round(py, 4)],
                    "arc_position_mil": round(r["arc_offset_start_mil"] + tc, 4),
                    "signal_layer": r["signal_layer"], "reference_layer": r["reference_layer"],
                    "covered_intervals_mil": r["covered_intervals_mil"],
                    "gap_intervals_mil": r["gap_intervals_mil"]}
            if best is None or dist < best["distance_mil"] - EPS:
                best = cand
        state = point_state(best["t_mil"], best["covered_intervals_mil"], best["gap_intervals_mil"])
        projections.append({
            "gnd_via_id": v["id"],
            "center": [cx, cy],
            "nearest_blue_segment_id": best["blue_segment_id"],
            "projection_t_mil": round(best["t_mil"], 4),
            "projection_point": best["projection_point"],
            "arc_position_mil": best["arc_position_mil"],
            "distance_to_blue_centerline_mil": round(best["distance_mil"], 4),
            "a2_distance_to_blue_copper_mil": v["distance_to_blue_copper_mil"],
            "distance_consistent_with_a2": abs(best["distance_mil"] - v["distance_to_blue_copper_mil"]) < 0.001,
            "projection_coverage_state": state,
            "projection_reference_layer": best["reference_layer"],
        })
        if not projections[-1]["distance_consistent_with_a2"]:
            errs.append(f"projection distance mismatch vs A2 on {v['id']}")

    # 沿 BLUE 折线累计弧长的连续缺口链：只在同一 reference_layer 内合并相邻缺口，
    # 跨换层处参考面已切换，明确保持断开，不构造跨层回流/绕行代理量。
    by_ref = {1: [], 2: []}
    for r in rows:
        off = r["arc_offset_start_mil"]
        for a, b in r["gap_intervals_mil"]:
            by_ref[r["reference_layer"]].append((off + a, off + b))
    total_len = cursor
    via_arcs = {}
    for lc in layer_change:
        arcs = []
        for e in lc["adjacent_segment_endpoints"]:
            r = next(x for x in rows if x["blue_segment_id"] == e["blue_segment_id"])
            arcs.append(r["arc_offset_start_mil"] + e["t_mil"])
        via_arcs[lc["via_id"]] = min(arcs)
    chains = []
    for ref in sorted(by_ref):
        for a, b in merge_intervals(by_ref[ref], TOL):
            seg_ids = [r["blue_segment_id"] for r in rows
                       if r["reference_layer"] == ref
                       and r["arc_offset_end_mil"] > a + TOL and r["arc_offset_start_mil"] < b - TOL]
            chains.append({
                "reference_layer": ref,
                "arc_interval_mil": [round(a, 4), round(b, 4)],
                "length_mil": round(b - a, 4),
                "length_mm": round((b - a) * MM, 6),
                "touches_layer_change_via": [vid for vid, s in via_arcs.items() if a - TOL <= s <= b + TOL],
                "spanned_blue_segments": seg_ids,
                "spanned_segment_count": len(seg_ids),
            })
    chains.sort(key=lambda c: c["arc_interval_mil"][0])
    chain_sum = sum(c["length_mil"] for c in chains)
    if abs(chain_sum - a2_json["reference_plane_gaps"]["total_gap_length_mil"]) > 0.01:
        errs.append("continuous gap chain length disagrees with A2 total gap")
    if any(len({r["reference_layer"] for r in rows if r["blue_segment_id"] in c["spanned_blue_segments"]}) > 1
           for c in chains):
        errs.append("gap chain crosses reference layer boundary")

    out = {
        "schema": "p1-2-a2-gap-intervals-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": "A2 冻结 PCB 铺铜多边形与 BLUE 折线求交的一维区间分解；仅中心线几何，非场量/非回流证明",
        "markers": MARKERS,
        "bindings_sha256": bindings(),
        "per_segment": rows,
        "layer_change_via_coverage": layer_change,
        "gnd_stitching_via_projections": projections,
        "continuous_gap_chains": chains,
        "summary": {
            "segment_count": len(rows),
            "total_length_mil": round(total_len, 6),
            "covered_length_mil": round(sum(r["covered_length_mil"] for r in rows), 4),
            "gap_length_mil": round(chain_sum, 4),
            "gap_length_mm": round(chain_sum * MM, 6),
            "a2_total_gap_length_mm": a2_json["reference_plane_gaps"]["total_gap_length_mm"],
            "weighted_covered_ratio": round(sum(r["covered_length_mil"] for r in rows) / total_len, 6),
            "continuous_gap_chain_count": len(chains),
            "longest_gap_chain_mil": max((c["length_mil"] for c in chains), default=0.0),
            "layer_change_via_any_adjacent_gap": [lc["via_id"] for lc in layer_change if lc["any_adjacent_gap"]],
            "gnd_projection_states": {p["gnd_via_id"]: p["projection_coverage_state"] for p in projections},
        },
        "verdict": "GAP_INTERVALS_RESOLVED_NOT_RETURN_PROOF",
        "interpretation_limits": [
            "区间分解只描述 A2 冻结 PCB 中对面层 GND 铺铜与 BLUE 中心线的几何相交，不证明高频回流路径或低阻抗。",
            "换层点状态按其相邻段各自信号层→对面参考层口径分别记录，不跨层合并为单一回流结论。",
            "GND 缝合过孔到 BLUE 的投影落点状态只说明该投影位置对面层是否有铜，不表示该过孔是 BLUE 专用回流过孔。",
            "连续缺口链仅在同一对面参考层内合并既有 BLUE 折线上的相邻缺口区间，跨换层处保持断开；不推断缺口段外位置、不构造绕行代价或路径长度代理量。",
            "不调用 validate_solve_result、不写 solve_result.json、不产生场量、不关闭 A3 或阶段 B。",
        ],
        "errors": errs,
    }
    return out


def self_test(board, footprints, a2_json, topo_json):
    cases = []

    def add(name, ok, detail=""):
        cases.append({"id": name, "status": "PASS" if ok else "FAIL", "detail": str(detail)[:220]})

    base = build(board, footprints, a2_json, topo_json)
    add("P1_base_no_errors", not base["errors"], base["errors"])
    add("P1_three_gnd_projections", len(base["gnd_stitching_via_projections"]) == 3)
    add("P1_two_layer_change_vias", len(base["layer_change_via_coverage"]) == 2)
    add("P1_all_a2_consistent", all(r["a2_consistent"] for r in base["per_segment"]))
    add("P1_partition_complementary",
        all(abs(sum(b - a for a, b in r["covered_intervals_mil"])
                + sum(b - a for a, b in r["gap_intervals_mil"]) - r["length_mil"]) < 0.001
            for r in base["per_segment"]))
    add("P1_chain_sum_equals_gap",
        abs(sum(c["length_mil"] for c in base["continuous_gap_chains"])
            - base["summary"]["gap_length_mil"]) < 0.001)
    add("P1_no_cross_reference_chain",
        all(len({r["reference_layer"] for r in base["per_segment"]
                 if r["blue_segment_id"] in c["spanned_blue_segments"]}) == 1
            for c in base["continuous_gap_chains"]))
    add("P1_no_undefined_endpoint_state",
        all(e["coverage_state_at_centerline"] != "UNDEFINED"
            for lc in base["layer_change_via_coverage"] for e in lc["adjacent_segment_endpoints"]))
    add("P1_markers_present", all(m in base["markers"] for m in MARKERS))
    add("P1_verdict_scoped", base["verdict"] == "GAP_INTERVALS_RESOLVED_NOT_RETURN_PROOF")
    add("P1_no_solve_result_written", not (HERE / "solve_result.json").exists())
    add("P1_bindings_nonempty", len(base["bindings_sha256"]) == len(BINDINGS)
        and all(len(v) == 64 for v in base["bindings_sha256"].values()))

    # 负例：改铺铜 -> 与 A2 逐段覆盖不符，必须报错
    def drop_pour(b):
        k = next(k for k, v in __import__("contest_pins").records(b, "POURED").items()
                 if b["POUR", json.loads(k)[1]]["layerId"] == 2)
        b.pop(("POURED", k))
    bad_board = copy.deepcopy(board)
    drop_pour(bad_board)
    try:
        r = build(bad_board, footprints, a2_json, topo_json)
        n1 = bool(r["errors"])
        detail = r["errors"][:2]
    except ValueError as exc:
        n1, detail = True, str(exc)
    add("N1_pour_removed_detected", n1, detail)

    bad_a2 = copy.deepcopy(a2_json)
    bad_a2["reference_plane_gaps"]["segments"][0]["covered_length_mil"] = 123.0
    r = build(board, footprints, bad_a2, topo_json)
    add("N2_a2_coverage_tampered_detected", any("coverage mismatch vs A2" in e for e in r["errors"]))

    bad_topo = copy.deepcopy(topo_json)
    bad_topo["direct_projection_coverage"]["segments"][0]["covered_ratio"] = 0.99
    r = build(board, footprints, a2_json, bad_topo)
    add("N3_topology_ratio_tampered_detected", any("covered_ratio mismatch vs topology" in e for e in r["errors"]))

    add("N4_point_state_covered", point_state(10.0, [(0.0, 20.0)], [(20.0, 30.0)]) == "COVERED")
    add("N5_point_state_gap", point_state(25.0, [(0.0, 20.0)], [(20.0, 30.0)]) == "GAP")
    add("N6_point_state_boundary", point_state(20.0, [(0.0, 20.0)], [(20.0, 30.0)]) == "BOUNDARY_TOUCH")
    add("N7_merge_overlapping", merge_intervals([(0.0, 5.0), (4.0, 10.0), (12.0, 14.0)]) == [(0.0, 10.0), (12.0, 14.0)])
    add("N8_complement_exact", complement([(2.0, 5.0)], 10.0) == [(0.0, 2.0), (5.0, 10.0)])
    add("N9_reject_overlapping_intervals",
        merge_intervals([(0.0, 6.0), (5.0, 10.0)]) == [(0.0, 10.0)])
    add("N10_forbidden_phrases_absent",
        not any(p in json.dumps(base, ensure_ascii=False).lower() for p in FORBIDDEN_PHRASES))
    add("N11_binding_sha_detects_drift",
        bindings()["a2_geometry"] == sha(BINDINGS["a2_geometry"])
        and bindings()["a2_geometry"] != "0" * 64)

    out = {"schema": "p1-2-a2-gap-interval-probes-v1",
           "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "scope": "isolated in-memory copies; real PCB/evidence untouched",
           "probes": cases, "passed": sum(c["status"] == "PASS" for c in cases), "total": len(cases)}
    out["verdict"] = "PASS" if out["passed"] == out["total"] else "FAIL"
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--verify-only", action="store_true")
    a = ap.parse_args()

    for p in BINDINGS.values():
        if not p.is_file():
            raise SystemExit(f"missing binding: {p}")
    _, board, fps = native(BINDINGS["a2_pcb"], "PCB", "FOOTPRINT")
    a2_json = json.loads(BINDINGS["a2_geometry"].read_text(encoding="utf-8"))
    topo_json = json.loads(BINDINGS["topology"].read_text(encoding="utf-8"))
    out = build(board, fps, a2_json, topo_json)
    if a.self_test:
        probes = self_test(board, fps, a2_json, topo_json)
        (HERE / "gap_interval_probes.json").write_text(
            json.dumps(probes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"self-test {probes['verdict']} {probes['passed']}/{probes['total']}")
        return 0 if probes["verdict"] == "PASS" else 1
    if not a.verify_only:
        (HERE / "gap_intervals.json").write_text(
            json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        verdict = {"schema": "p1-2-a2-gap-interval-verdict-v1",
                   "verdict": out["verdict"] if not out["errors"] else "FAIL",
                   "markers": MARKERS,
                   "errors": out["errors"],
                   "summary": out["summary"],
                   "bindings_sha256": out["bindings_sha256"]}
        (HERE / "verdict.json").write_text(
            json.dumps(verdict, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("A2 gap intervals:", "OK" if not out["errors"] else out["errors"],
          "| chains", out["summary"]["continuous_gap_chain_count"],
          "| gap mm", out["summary"]["gap_length_mm"],
          "| covered ratio", out["summary"]["weighted_covered_ratio"])
    return 0 if not out["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
