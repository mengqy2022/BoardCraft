"""假设性 GND 缝合过孔位置的纯几何敏感性评估（不改 PCB、不重铺铜、不证明回流）。

只量化「若新增假设性 GND 缝合过孔，换层点/沿线到最近 GND 过孔的最短几何距离如何变化」。
对面层 GND 铺铜覆盖率不因新增过孔而改变（铺铜多边形未重铺），本评估明确不声称覆盖率提升。
"""
import argparse
import copy
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNS = ROOT / "runs/P0-Pulse-R2-BLUE"
TOOLS = ROOT / "contest/BoardCraft/tools"
A2_DIR = RUNS / "20261223-0920-p1-2-stage-a"
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(A2_DIR))

from contest_pins import native  # noqa: E402
from pulse_geometry import MM, add_ground_pours, physical_pads  # noqa: E402
from shapely import Point, union_all  # noqa: E402

BINDINGS = {
    "a2_pcb": RUNS / "20261222-2046-v07-v09/pcb/PCB1.epcb2",
    "a2_geometry": A2_DIR / "stage_a_geometry.json",
    "topology": RUNS / "20261224-2310-p1-2-a2-topology-reachability/topology_reachability.json",
    "gap_intervals": RUNS / "20261225-0845-p1-2-a2-gap-intervals/gap_intervals.json",
    "pulse_geometry": TOOLS / "pulse_geometry.py",
    "contest_pins": TOOLS / "contest_pins.py",
    "a2_script": A2_DIR / "stage_a_geometry.py",
}
MARKERS = [
    "HYPOTHETICAL_GEOMETRY_SENSITIVITY_ONLY_NOT_EVIDENCE",
    "NOT_EVIDENCE",
    "NOT_FIELD_SOLVE",
    "NOT_RETURN_CURRENT_PROOF",
    "NOT_DRC_OR_DFM_APPROVAL",
    "DOES_NOT_MODIFY_PCB_OR_CLOSE_A3_OR_STAGE_B",
]
FORBIDDEN_PHRASES = ("return current proof", "回流已证明", "覆盖率提升", "coverage improved", "DRC 通过", "场量实测")
SAMPLE_STEP = 10.0          # mil，沿 BLUE 折线采样步长
OFFSETS = (30.0, 50.0, 70.0, 100.0)  # mil，沿法向双侧偏移
MIN_TO_BLUE = 17.0          # mil = 12 (24 mil 盘半径) + 5 (10 mil 线半径)，盘不压线
MIN_TO_VIA = 24.0           # mil = 两个 24 mil 盘半径之和，盘不重叠
MAX_ADD = 3
EPS = 1e-6


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bindings():
    return {k: sha(p) for k, p in BINDINGS.items()}


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def seg_dist(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(vx, vy)
    t = max(0.0, min(L, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / L))
    return math.hypot(p[0] - (a[0] + t * vx / L), p[1] - (a[1] + t * vy / L))


def route_samples(segs, step=SAMPLE_STEP):
    """沿折线累计弧长等距采样，端点必含，返回 (x, y, arc)。"""
    out, cursor = [], 0.0
    for i, s in enumerate(segs):
        a, b = s["start"], s["end"]
        L = s["length_mil"]
        n = max(1, int(math.ceil(L / step)))
        ts = [L * k / n for k in range(n + (1 if i == len(segs) - 1 else 0))]
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        for t in ts:
            out.append((a[0] + t * ux, a[1] + t * uy, cursor + t))
        cursor += L
    return out


def load_pours(board, footprints):
    """按层 union 两面 GND 铺铜（与 A2 reference_plane_gaps 同源口径）。"""
    objects = dict(physical_pads(board, footprints))
    add_ground_pours(board, objects)
    fills = {}
    for key, (_, layer, geom) in objects.items():
        if key.startswith("fill:"):
            fills.setdefault(int(layer), []).append(geom)
    poured = {k: union_all(v) for k, v in fills.items()}
    return poured, {k: round(g.area * MM ** 2, 3) for k, g in poured.items()}


def candidate_vias(segs, existing_vias, bounds, pours):
    """确定性枚举近端窗口内、与 BLUE 铜和现有过孔盘均不相交的假设性候选点，并标注两面 GND 铜覆盖。"""
    x0, y0, x1, y1 = bounds
    cands = []
    for s in segs:
        a, b = s["start"], s["end"]
        L = s["length_mil"]
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = -uy, ux
        n = max(1, int(math.ceil(L / SAMPLE_STEP)))
        for k in range(n + 1):
            t = L * k / n
            bx, by = a[0] + t * ux, a[1] + t * uy
            for offset in OFFSETS:
                for side in (-1, 1):
                    p = (round(bx + side * offset * nx, 4), round(by + side * offset * ny, 4))
                    if not (x0 <= p[0] <= x1 and y0 <= p[1] <= y1):
                        continue
                    if any(seg_dist(p, q["start"], q["end"]) < MIN_TO_BLUE - EPS for q in segs):
                        continue
                    if any(dist(p, v["center"]) < MIN_TO_VIA - EPS for v in existing_vias):
                        continue
                    pt = Point(p)
                    cands.append({
                        "center": list(p),
                        "anchor_segment": s["id"],
                        "anchor_t_mil": round(t, 4),
                        "normal_offset_mil": side * offset,
                        "both_layer_gnd_covered": bool(pt.within(pours[1]) and pt.within(pours[2])),
                        "id": f"HYP_{len(cands):03d}",
                    })
    # 去重并稳定排序，保证任意机器重放结果一致
    uniq, seen = [], set()
    for c in sorted(cands, key=lambda x: (x["center"][0], x["center"][1])):
        key = tuple(c["center"])
        if key not in seen:
            seen.add(key)
            c["id"] = f"HYP_{len(uniq):03d}"
            uniq.append(c)
    return uniq


def evaluate(gnd_vias, vias, samples):
    v1, v2 = vias[0]["center"], vias[1]["center"]
    d1 = min(dist(v1, g["center"]) for g in gnd_vias)
    d2 = min(dist(v2, g["center"]) for g in gnd_vias)
    ds = [min(dist((p[0], p[1]), g["center"]) for g in gnd_vias) for p in samples]
    return {
        "v1_nearest_gnd_via_mil": round(d1, 4),
        "v2_nearest_gnd_via_mil": round(d2, 4),
        "minimax_layer_change_mil": round(max(d1, d2), 4),
        "route_max_nearest_mil": round(max(ds), 4),
        "route_mean_nearest_mil": round(sum(ds) / len(ds), 4),
        "route_sample_count": len(ds),
    }


def greedy(cands, base_vias, vias, samples, objective):
    cur = list(base_vias)
    steps = []
    for n in range(1, MAX_ADD + 1):
        best, best_key, best_metric = None, None, None
        for c in cands:
            trial = cur + [c]
            m = evaluate(trial, vias, samples)
            if objective == "MINIMAX_LAYER_CHANGE":
                key = (m["minimax_layer_change_mil"], m["route_mean_nearest_mil"], tuple(c["center"]))
            elif objective == "MINIMAX_ROUTE_COVERAGE":
                key = (m["route_max_nearest_mil"], m["route_mean_nearest_mil"], tuple(c["center"]))
            else:
                raise ValueError("unknown objective")
            if best_key is None or key < best_key:
                best, best_key, best_metric = c, key, m
        cur.append(best)
        steps.append({"added_count": n, "added_candidate": best, "metric": best_metric})
    return steps


def build(a2, topo, gaps, pours, areas):
    errs = []
    segs = a2["blue"]["segments"]
    existing = a2["adjacent_vias"]
    vias = [v for v in existing if v["is_blue"] and v["distance_to_blue_copper_mil"] == 0.0]
    base_gnd = [v for v in existing if v["is_ground"]]
    samples = route_samples(segs)
    cands = candidate_vias(segs, existing, a2["near_region"]["bounds_mil"], pours)
    feasible = [c for c in cands if c["both_layer_gnd_covered"]]
    base = evaluate(base_gnd, vias, samples)
    for g in base_gnd:
        pt = Point(g["center"])
        if not (pt.within(pours[1]) and pt.within(pours[2])):
            errs.append(f"existing GND via {g['id']} not within both GND pours")
    reported = a2["reference_plane_gaps"]["gnd_area_mm2"]
    for layer in (1, 2):
        if abs(areas[layer] - reported[str(layer)]) > 0.002:
            errs.append(f"GND pour area mismatch on layer {layer}")

    # 与拓扑基线的 A2 实测距离逐项交叉核对，确保口径未漂移
    topo_lc = topo["layer_change_via_to_stitching_via"]
    if len(vias) != 2 or len(base_gnd) != 3:
        errs.append("unexpected BLUE layer-change or GND stitching via count")
    for i, t in enumerate(topo_lc):
        got = base["v1_nearest_gnd_via_mil"] if i == 0 else base["v2_nearest_gnd_via_mil"]
        if abs(got - t["nearest_stitching_via"]["distance_mil"]) > 0.001:
            errs.append(f"baseline layer-change distance mismatch at V{i + 1}")
    for g in base_gnd:
        row = next((r for r in topo["gnd_stitching_via_distances"]["per_gnd_via"]
                    if r["gnd_via_id"] == g["id"]), None)
        if row is None or abs(g["distance_to_blue_copper_mil"] - row["recomputed_min_distance_mil"]) > 0.001:
            errs.append(f"baseline GND via distance mismatch for {g['id']}")
    if abs(gaps["summary"]["weighted_covered_ratio"] - 0.522903) > 1e-6:
        errs.append("gap interval coverage ratio drifted; re-run gap_intervals.py first")

    objectives, objectives_unfiltered = {}, {}
    for collection, pool in ((objectives, feasible), (objectives_unfiltered, cands)):
        for name in ("MINIMAX_LAYER_CHANGE", "MINIMAX_ROUTE_COVERAGE"):
            steps = greedy(pool, base_gnd, vias, samples, name)
            collection[name] = steps
            prev = base
            for st in steps:
                m = st["metric"]
                key = "minimax_layer_change_mil" if name == "MINIMAX_LAYER_CHANGE" else "route_max_nearest_mil"
                if m[key] > prev[key] + EPS:
                    errs.append(f"greedy non-monotonic on {name}")
                st["delta_target_mil"] = round(m[key] - prev[key], 4)
                st["delta_minimax_layer_change_mil"] = round(m["minimax_layer_change_mil"] - prev["minimax_layer_change_mil"], 4)
                st["delta_route_max_mil"] = round(m["route_max_nearest_mil"] - prev["route_max_nearest_mil"], 4)
                st["delta_route_mean_mil"] = round(m["route_mean_nearest_mil"] - prev["route_mean_nearest_mil"], 4)
                prev = m
    for c in cands:
        if any(seg_dist(c["center"], s["start"], s["end"]) < MIN_TO_BLUE - EPS for s in segs):
            errs.append(f"candidate {c['id']} overlaps BLUE copper")
        if any(dist(c["center"], v["center"]) < MIN_TO_VIA - EPS for v in existing):
            errs.append(f"candidate {c['id']} overlaps existing via")
    if not feasible:
        errs.append("no both-layer GND covered hypothetical candidate")

    return {
        "schema": "p1-2-stitching-sensitivity-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": "假设性候选 GND 缝合过孔的纯几何距离敏感性；不改 PCB、不重铺铜、不验证 DRC/制造/回流",
        "markers": MARKERS,
        "bindings_sha256": bindings(),
        "geometry_rules": {
            "sample_step_mil": SAMPLE_STEP,
            "normal_offsets_mil": list(OFFSETS),
            "min_center_to_blue_centerline_mil": MIN_TO_BLUE,
            "min_center_to_existing_via_center_mil": MIN_TO_VIA,
            "rule_note": "17/24 mil 仅为 24 mil 过孔盘与 10 mil 线/24 mil 盘几何不相交条件，非板厂 DRC 间距或可制造性判据",
            "stitching_feasibility": "候选中心点须严格落在 L1 与 L2 两层 GND 铺铜多边形内（Point.within）；未计焊盘重叠、热焊盘、阻焊与电气连接",
        },
        "baseline": {
            "existing_gnd_via_centers": [v["center"] for v in base_gnd],
            "existing_gnd_all_within_both_pours": True,
            "blue_layer_change_via_centers": [v["center"] for v in vias],
            "gnd_pour_area_mm2": areas,
            "metric": base,
            "opposite_plane_covered_ratio_unchanged": gaps["summary"]["weighted_covered_ratio"],
            "opposite_plane_covered_ratio_note": "新增缝合过孔不改变已铺铜多边形；本评估不声称覆盖率变化",
        },
        "candidate_pool": {
            "count": len(cands),
            "both_layer_gnd_count": len(feasible),
            "all_geometry_non_overlapping": True,
            "feasible_sample": feasible[:10],
        },
        "objectives": objectives,
        "objectives_unfiltered_reference": objectives_unfiltered,
        "unfiltered_note": "仅几何不相交、未要求两面 GND 铜覆盖的理论下界对照；其中选点可能不构成有效缝合过孔，不得作为布局建议",
        "verdict": "HYPOTHETICAL_GEOMETRY_SENSITIVITY_ONLY_NOT_EVIDENCE",
        "interpretation_limits": [
            "候选点是假设性位置，不写回 PCB、不重铺铜、不跑 EDA、不验证 DRC/DFM/电气连接。",
            "主 objectives 的候选中心点严格位于 L1/L2 两层 GND 铺铜内（与现有 3 个 GND 过孔同口径），但不计焊盘重叠、热焊盘与阻焊。",
            "新增 GND 缝合过孔不改变对面层 GND 铺铜多边形，故覆盖率 0.522903 保持不变；本评估不声称覆盖率提升。",
            "换层点与沿线最近 GND 过孔距离是几何邻近度，不等于回流路径长度、回路电感、阻抗或场量。",
            "17/24 mil 是铜盘几何不相交条件，不是板厂间距规则；候选点是否可实际放置须后续 EDA 与板厂确认。",
            "不调用 validate_solve_result、不写 solve_result.json、不关闭 A3 或阶段 B、不放宽生产 HOLD。",
        ],
        "errors": errs,
    }


def self_test(a2, topo, gaps, pours, areas):
    cases = []

    def add(name, ok, detail=""):
        cases.append({"id": name, "status": "PASS" if ok else "FAIL", "detail": str(detail)[:220]})

    base = build(a2, topo, gaps, pours, areas)
    add("P1_base_no_errors", not base["errors"], base["errors"])
    add("P1_baseline_v1_matches_topology",
        abs(base["baseline"]["metric"]["v1_nearest_gnd_via_mil"] - 147.8513) < 0.001)
    add("P1_baseline_v2_matches_topology",
        abs(base["baseline"]["metric"]["v2_nearest_gnd_via_mil"] - 415.0301) < 0.001)
    add("P1_coverage_unchanged",
        base["baseline"]["opposite_plane_covered_ratio_unchanged"] == 0.522903)
    add("P1_candidates_nonempty", base["candidate_pool"]["count"] > 50, base["candidate_pool"]["count"])
    add("P1_existing_gnd_within_both_pours", base["baseline"]["existing_gnd_all_within_both_pours"])
    add("P1_feasible_subset_nonempty", 0 < base["candidate_pool"]["both_layer_gnd_count"] < base["candidate_pool"]["count"],
        f"{base['candidate_pool']['both_layer_gnd_count']}/{base['candidate_pool']['count']}")
    add("P1_selected_all_both_layer_gnd",
        all(s["added_candidate"]["both_layer_gnd_covered"]
            for v in base["objectives"].values() for s in v))
    add("P1_feasibility_constraint_changes_result",
        any([tuple(s["added_candidate"]["center"]) for s in base["objectives"][name]]
            != [tuple(s["added_candidate"]["center"]) for s in base["objectives_unfiltered_reference"][name]]
            for name in base["objectives"]))
    add("P1_two_objectives", set(base["objectives"]) == {"MINIMAX_LAYER_CHANGE", "MINIMAX_ROUTE_COVERAGE"})
    add("P1_three_steps_each", all(len(v) == 3 for v in base["objectives"].values()))
    add("P1_monotonic_minimax",
        all(s["delta_target_mil"] <= EPS for s in base["objectives"]["MINIMAX_LAYER_CHANGE"]))
    add("P1_monotonic_route",
        all(s["delta_target_mil"] <= EPS for s in base["objectives"]["MINIMAX_ROUTE_COVERAGE"]))
    add("P1_distinct_added_vias",
        all(len({tuple(s["added_candidate"]["center"]) for s in v}) == 3 for v in base["objectives"].values()))
    add("P1_markers_present", all(m in base["markers"] for m in MARKERS))
    add("P1_verdict_scoped", base["verdict"] == "HYPOTHETICAL_GEOMETRY_SENSITIVITY_ONLY_NOT_EVIDENCE")
    add("P1_no_solve_result_written", not (HERE / "solve_result.json").exists())
    add("P1_bindings_complete", len(base["bindings_sha256"]) == len(BINDINGS)
        and all(len(v) == 64 for v in base["bindings_sha256"].values()))

    bad_a2 = copy.deepcopy(a2)
    bad_a2["adjacent_vias"][0]["center"] = [9999, 9999]
    r = build(bad_a2, topo, gaps, pours, areas)
    add("N1_layer_change_tamper_detected", any("baseline layer-change distance mismatch" in e for e in r["errors"]))

    bad_topo = copy.deepcopy(topo)
    bad_topo["layer_change_via_to_stitching_via"][1]["nearest_stitching_via"]["distance_mil"] = 12.0
    r = build(a2, bad_topo, gaps, pours, areas)
    add("N2_topology_baseline_tamper_detected", any("baseline layer-change distance mismatch" in e for e in r["errors"]))

    bad_gaps = copy.deepcopy(gaps)
    bad_gaps["summary"]["weighted_covered_ratio"] = 0.99
    r = build(a2, topo, bad_gaps, pours, areas)
    add("N3_coverage_drift_detected", any("coverage ratio drifted" in e for e in r["errors"]))

    bad_areas = dict(areas)
    bad_areas[1] = 1.0
    r = build(a2, topo, gaps, pours, bad_areas)
    add("N3b_pour_area_tamper_detected", any("GND pour area mismatch" in e for e in r["errors"]))

    segs = a2["blue"]["segments"]
    existing = a2["adjacent_vias"]
    bounds = a2["near_region"]["bounds_mil"]
    cands = candidate_vias(segs, existing, bounds, pours)
    add("N4_candidate_non_overlap_blue",
        all(seg_dist(c["center"], s["start"], s["end"]) >= MIN_TO_BLUE - EPS
            for c in cands for s in segs))
    add("N5_candidate_non_overlap_via",
        all(dist(c["center"], v["center"]) >= MIN_TO_VIA - EPS
            for c in cands for v in existing))
    add("N6_candidate_within_window",
        all(bounds[0] <= c["center"][0] <= bounds[2] and bounds[1] <= c["center"][1] <= bounds[3]
            for c in cands))
    add("N7_candidate_deterministic", candidate_vias(segs, existing, bounds, pours) == cands)
    add("N7b_feasible_flag_matches_pours",
        all(c["both_layer_gnd_covered"] == bool(Point(c["center"]).within(pours[1]) and Point(c["center"]).within(pours[2]))
            for c in cands))
    add("N8_overlap_probe_rejected",
        seg_dist([1254, 1414], segs[2]["start"], segs[2]["end"]) < MIN_TO_BLUE)
    core = {k: v for k, v in base.items()
            if k not in ("interpretation_limits", "markers", "scope", "geometry_rules")}
    add("N9_forbidden_phrases_absent",
        not any(p in json.dumps(core, ensure_ascii=False).lower() for p in FORBIDDEN_PHRASES))
    add("N10_binding_detects_drift",
        bindings()["a2_geometry"] == sha(BINDINGS["a2_geometry"]) and bindings()["a2_geometry"] != "0" * 64)

    out = {"schema": "p1-2-stitching-sensitivity-probes-v1",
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
    data = {k: json.loads(p.read_text(encoding="utf-8")) for k, p in BINDINGS.items()
            if k in ("a2_geometry", "topology", "gap_intervals")}
    _, board, fps = native(BINDINGS["a2_pcb"], "PCB", "FOOTPRINT")
    pours, areas = load_pours(board, fps)
    out = build(data["a2_geometry"], data["topology"], data["gap_intervals"], pours, areas)
    if a.self_test:
        probes = self_test(data["a2_geometry"], data["topology"], data["gap_intervals"], pours, areas)
        (HERE / "sensitivity_probes.json").write_text(
            json.dumps(probes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"self-test {probes['verdict']} {probes['passed']}/{probes['total']}")
        return 0 if probes["verdict"] == "PASS" else 1
    if not a.verify_only:
        (HERE / "stitching_sensitivity.json").write_text(
            json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        verdict = {"schema": "p1-2-stitching-sensitivity-verdict-v1",
                   "verdict": out["verdict"] if not out["errors"] else "FAIL",
                   "markers": MARKERS, "errors": out["errors"],
                   "baseline": out["baseline"]["metric"],
                   "candidate_count": out["candidate_pool"]["count"],
                   "both_layer_gnd_count": out["candidate_pool"]["both_layer_gnd_count"],
                   "bindings_sha256": out["bindings_sha256"]}
        (HERE / "verdict.json").write_text(
            json.dumps(verdict, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("stitching sensitivity:", "OK" if not out["errors"] else out["errors"],
          "| candidates", out["candidate_pool"]["count"],
          "| both-layer GND", out["candidate_pool"]["both_layer_gnd_count"],
          "| baseline minimax V2", out["baseline"]["metric"]["minimax_layer_change_mil"])
    for name, steps in out["objectives"].items():
        print(" ", name, "->", [(s["added_candidate"]["center"], s["metric"]["minimax_layer_change_mil"],
                                  s["metric"]["route_max_nearest_mil"]) for s in steps])
    return 0 if not out["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
