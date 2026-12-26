"""A2 纯几何/拓扑回流路径可达性分析（只读、离线、不产生场量）。

唯一几何真源是 A2 stage_a_geometry.json；本脚本不重跑 EDA、不解析铺铜多边形、
不做场求解，只从 A2 已冻结的段坐标、过孔坐标、覆盖比例构造图模型并做可达性判定。
"""
import argparse
import hashlib
import json
import math
import tempfile
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MM_PER_MIL = 0.0254

BINDINGS = {
    "pcb": "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/pcb/PCB1.epcb2",
    "a2_geometry": "runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.json",
    "a2_verdict": "runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/verdict.json",
    "baseline": "runs/P0-Pulse-R2-BLUE/20261222-2350-p1-2-plan/blue_return_baseline.json",
    "contract": "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json",
    "preflight": "contest/BoardCraft/examples/F_Pulse_R2/evidence/preflight.json",
    "a3_b_skeleton": "runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/a3_b_skeleton.json",
    "a3_4_lock": "runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/a3_4_lock.json",
    "stage_abc_gate": "runs/P0-Pulse-R2-BLUE/20261223-1647-p1-2-stage-gate/p1_2_stage_gate.json",
    "p1_readiness": "runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/p1_readiness.json",
    "waiver": "runs/P0-Pulse-R2-BLUE/20261224-1455-p1-2-assumed-condition-drill/EXTERNAL_ORIGINALS_WAIVER.md",
    "convergence": "runs/P0-Pulse-R2-BLUE/20261224-1655-p1-2-two-level-convergence-drill/convergence_comparison.json",
}

EXPECTED_SHA = {
    "pcb": "2e186399c2d2df3456c3bb820daac289cdf39eb3c32e5c9359c0058f2a280ab3",
    "a2_geometry": "833c285a144c14e354afa265f8cf4c897ce3f89e7cc687da8183fef94476b673",
    "a2_verdict": "5211167ccb51167dda21d37e8cd1f0736370f2fc848327df5b601f227c3c68ac",
    "baseline": "eab7d2a9393517a7e3016a7b9dc38b305dc83885d5ad87a91898c717457f3e6c",
    "contract": "b9e1402c6295b564fc2a389de1b5d6e4ffecad3484342f81b58846467bbc4905",
    "preflight": "4ffde6de2acbf7aef26a5e9101b105df8335298c58a6210f29098777de10cc1a",
    "a3_b_skeleton": "cbe069e78967dc43334edb3a8f47869d128bfd2e9e497097a013812f2af6ad84",
    "a3_4_lock": "766ad050d89bb5fa6cc8e12798de21b70bd36350612fb13d402ceb33daeefe3c",
    "stage_abc_gate": "97a05654c49a006f7f5f56b8aa4da4ef0e25cd49acbadabad9e4e1f4b672ac48",
    "p1_readiness": "37e5c1b3eeb78326172a8fe6c815f0d46a69b5218fc8d8c6942c99d78e4a9930",
    "waiver": "4063f06a8d40915f1e36d50ffb9f73e576fd7860b74cdf7b0238773ad0d24991",
    "convergence": "83806985b57624a1b26d7e5b2b8b189f12785736a5db539e0a71f06f919b127e",
}

CLASSIFICATION_THRESHOLDS = {
    "DIRECT_CONTINUOUS": "covered_ratio >= 0.90",
    "DIRECT_PARTIAL": "0.20 <= covered_ratio < 0.90",
    "DIRECT_WEAK": "covered_ratio < 0.20",
    "note": "分析分类阈值，非 A3-4 收敛判据、非产品验收判据",
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest() if Path(p).is_file() else None


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def dump_json(p, obj):
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def pt_seg_dist(p, a, b):
    ax, ay = float(a[0]), float(a[1])
    bx, by = float(b[0]), float(b[1])
    px, py = float(p[0]), float(p[1])
    dx, dy = bx - ax, by - ay
    den = dx * dx + dy * dy
    if den == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / den))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def seg_len(a, b):
    return math.hypot(float(b[0]) - float(a[0]), float(b[1]) - float(a[1]))


def classify(ratio):
    if ratio >= 0.90:
        return "DIRECT_CONTINUOUS"
    if ratio >= 0.20:
        return "DIRECT_PARTIAL"
    return "DIRECT_WEAK"


def signal_chain(a2):
    segs = a2["blue"]["segments"]
    vias = a2["blue"]["vias"]
    seg_by_id = {s["id"]: s for s in segs}
    via_by_pt = {tuple(v["center"]): v for v in vias}

    # 端点坐标聚合为 junction；换层过孔依附于同坐标 junction，不额外制造并行边
    junctions = {}
    for s in segs:
        for side in ("start", "end"):
            p = tuple(s[side])
            junctions.setdefault(p, {"point": list(p), "segments": [], "via": None})
            junctions[p]["segments"].append(s["id"])
    for p, v in via_by_pt.items():
        if p not in junctions:
            junctions[p] = {"point": list(p), "segments": [], "via": v["id"]}
        else:
            junctions[p]["via"] = v["id"]
    jids = sorted(junctions, key=lambda p: (p[0], p[1]))
    adj = {p: set() for p in jids}
    edge_layer = {}
    for s in segs:
        a, b = tuple(s["start"]), tuple(s["end"])
        adj[a].add(b)
        adj[b].add(a)
        edge_layer[(a, b)] = edge_layer[(b, a)] = s["layerId"]

    seen, comps = set(), []
    for p in jids:
        if p in seen:
            continue
        q, comp = deque([p]), []
        seen.add(p)
        while q:
            u = q.popleft()
            comp.append(u)
            for w in sorted(adj[u]):
                if w not in seen:
                    seen.add(w)
                    q.append(w)
        comps.append(sorted(comp))

    endpoints = [p for p in jids if len(adj[p]) == 1]
    order = []
    if len(comps) == 1 and len(endpoints) == 2 and all(len(adj[p]) <= 2 for p in jids):
        cur, prev = endpoints[0], None
        while True:
            order.append(cur)
            nxt = [w for w in sorted(adj[cur]) if w != prev]
            if not nxt:
                break
            prev, cur = cur, nxt[0]

    total = sum(s["length_mil"] for s in segs)
    cum, layers, handoffs, trace = 0.0, {"1": 0.0, "2": 0.0}, [], []
    if order:
        trace.append({"node": f"TERMINAL_{order[0][0]}_{order[0][1]}", "type": "open_terminal",
                      "center": list(order[0]), "cumulative_mil": 0.0})
    for idx, p in enumerate(order):
        if idx > 0:
            prev_p = order[idx - 1]
            s = next(x for x in segs if {tuple(x["start"]), tuple(x["end"])} == {prev_p, p})
            cum += s["length_mil"]
            layers[str(s["layerId"])] = layers.get(str(s["layerId"]), 0.0) + s["length_mil"]
            trace.append({"node": s["id"], "type": "segment", "layerId": s["layerId"],
                          "start": s["start"], "end": s["end"], "length_mil": s["length_mil"],
                          "cumulative_mil": round(cum, 6),
                          "cumulative_ratio": round(cum / total, 6) if total else None})
        j = junctions[p]
        if j["via"]:
            before = edge_layer.get((order[idx - 1], p)) if idx > 0 else None
            after = edge_layer.get((p, order[idx + 1])) if idx + 1 < len(order) else None
            handoffs.append({"via_id": j["via"], "junction": list(p), "center": list(p),
                             "cumulative_mil": round(cum, 6),
                             "cumulative_ratio": round(cum / total, 6) if total else None,
                             "layer_before": before, "layer_after": after,
                             "switches_signal_layer": before is not None and after is not None and before != after})
            trace.append({"node": j["via"], "type": "blue_layer_change_via", "center": list(p),
                          "cumulative_mil": round(cum, 6)})
    if order:
        trace.append({"node": f"TERMINAL_{order[-1][0]}_{order[-1][1]}", "type": "open_terminal",
                      "center": list(order[-1]), "cumulative_mil": round(cum, 6)})

    return {
        "junction_count": len(jids), "component_count": len(comps),
        "is_single_simple_path": len(order) == len(jids) and len(comps) == 1 and len(endpoints) == 2,
        "open_endpoints": [list(p) for p in endpoints], "ordered_chain": trace,
        "layer_change_vias": handoffs,
        "length_by_layer_mil": {k: round(v, 6) for k, v in sorted(layers.items())},
        "total_length_mil": round(total, 6),
        "total_length_mm": round(total * MM_PER_MIL, 6),
        "a2_reported_total_length_mil": a2["blue"]["total_length_mil"],
        "length_self_consistent": abs(total - a2["blue"]["total_length_mil"]) < 1e-3,
    }


def reference_plane_graph(a2):
    gnd_vias = [v for v in a2["adjacent_vias"] if v.get("is_ground") is True]
    nodes = ["GND_L1", "GND_L2"]
    edges = []
    for v in gnd_vias:
        if v["netName"] == "GND":
            edges.append({"via_id": v["id"], "center": v["center"],
                          "connects": ["GND_L1", "GND_L2"],
                          "distance_to_blue_copper_mil": v["distance_to_blue_copper_mil"],
                          "proven_return_for_blue": v["proven_return_for_blue"]})
    adj = {n: set() for n in nodes}
    for e in edges:
        for n in e["connects"]:
            adj[n].update(x for x in e["connects"] if x != n)
    seen, comps = set(), []
    for n in nodes:
        if n not in seen:
            q, comp = deque([n]), []
            seen.add(n)
            while q:
                u = q.popleft()
                comp.append(u)
                for w in sorted(adj[u]):
                    if w not in seen:
                        seen.add(w)
                        q.append(w)
            comps.append(sorted(comp))
    areas = a2["reference_plane_gaps"]["gnd_area_mm2"]
    return {
        "model_assumption": "两层均设 GND 铺铜，缝合过孔连接两面铜片（用户结构口径）；不代表高频回流或低阻抗",
        "nodes": [{"id": n, "gnd_pour_area_mm2": areas.get(n.split("_")[1])} for n in nodes],
        "stitching_via_count": len(edges),
        "stitching_vias": edges,
        "component_count": len(comps),
        "components": comps,
        "topologically_connected": len(comps) == 1 and len(edges) >= 1,
        "dedicated_blue_return_via_count": sum(1 for v in gnd_vias if v.get("proven_return_for_blue") is True),
    }


def coverage_analysis(a2):
    segs = {s["id"]: s for s in a2["blue"]["segments"]}
    rows = []
    total_len, total_cov, total_gap = 0.0, 0.0, 0.0
    for r in a2["reference_plane_gaps"]["segments"]:
        s = segs.get(r["blue_segment"])
        if s is None:
            rows.append({"blue_segment": r["blue_segment"], "missing_blue_segment": True,
                         "cover_plus_gap_consistent": False})
            continue
        total_len += s["length_mil"]
        total_cov += r["covered_length_mil"]
        total_gap += r["gap_length_mil"]
        rows.append({
            "blue_segment": r["blue_segment"],
            "signal_layer": r["signal_layer"],
            "opposite_reference_layer": r["reference_layer"],
            "reference_node": f"GND_L{r['reference_layer']}",
            "segment_length_mil": s["length_mil"],
            "covered_length_mil": r["covered_length_mil"],
            "gap_length_mil": r["gap_length_mil"],
            "gap_length_mm": r["gap_length_mm"],
            "covered_ratio": r["covered_ratio"],
            "direct_projection_class": classify(r["covered_ratio"]),
            "cover_plus_gap_consistent": abs(r["covered_length_mil"] + r["gap_length_mil"] - s["length_mil"]) < 1e-3,
        })
    tot = a2["reference_plane_gaps"]
    worst = max(rows, key=lambda x: x.get("gap_length_mil", -1.0))
    return {
        "scope": "POUR/POURED 轮廓与 BLUE 中心线的几何相交长度；不含缺口在段内的具体位置断言",
        "classification_thresholds": CLASSIFICATION_THRESHOLDS,
        "segments": rows,
        "weighted_covered_ratio": round(total_cov / total_len, 6) if total_len else None,
        "weighted_gap_ratio": round(total_gap / total_len, 6) if total_len else None,
        "total_length_mil": round(total_len, 4),
        "total_covered_mil": round(total_cov, 4),
        "total_gap_mil": round(total_gap, 4),
        "total_gap_mm": round(total_gap * MM_PER_MIL, 6),
        "a2_reported_gap_mm": tot["total_gap_length_mm"],
        "gap_total_consistent": abs(total_gap - tot["total_gap_length_mil"]) < 1e-3
                               and abs(total_gap * MM_PER_MIL - tot["total_gap_length_mm"]) < 1e-5,
        "longest_gap_segment": worst["blue_segment"],
        "longest_gap_mil": worst["gap_length_mil"],
        "longest_gap_share_of_total": round(worst["gap_length_mil"] / total_gap, 6) if total_gap else None,
        "class_counts": {c: sum(1 for r in rows if r.get("direct_projection_class") == c)
                         for c in ("DIRECT_CONTINUOUS", "DIRECT_PARTIAL", "DIRECT_WEAK")},
    }


def gnd_via_distances(a2):
    segs = a2["blue"]["segments"]
    gnd = [v for v in a2["adjacent_vias"] if v.get("is_ground") is True]
    matrix = []
    for v in gnd:
        per_seg = {}
        for s in segs:
            d = pt_seg_dist(v["center"], s["start"], s["end"])
            per_seg[s["id"]] = round(d, 4)
            matrix.append({
                "gnd_via_id": v["id"], "center": v["center"],
                "blue_segment": s["id"], "signal_layer": s["layerId"],
                "opposite_reference_layer": 3 - s["layerId"],
                "point_to_segment_mil": round(d, 4),
                "point_to_segment_mm": round(d * MM_PER_MIL, 6),
            })
        # 按 A2 同口径复算：点到 BLUE 铜（5 段线段）最短距离
        recomputed = min(per_seg.values())
        v["_recomputed_min_mil"] = recomputed
    per_via = []
    for v in gnd:
        per_via.append({
            "gnd_via_id": v["id"], "center": v["center"],
            "nearest_blue_segment": min(
                (m for m in matrix if m["gnd_via_id"] == v["id"]),
                key=lambda x: x["point_to_segment_mil"])["blue_segment"],
            "recomputed_min_distance_mil": v["_recomputed_min_mil"],
            "a2_reported_distance_mil": v["distance_to_blue_copper_mil"],
            "a2_distance_consistent": abs(v["_recomputed_min_mil"] - v["distance_to_blue_copper_mil"]) < 1e-3,
        })
    per_segment = []
    for s in segs:
        cand = [m for m in matrix if m["blue_segment"] == s["id"]]
        best = min(cand, key=lambda x: x["point_to_segment_mil"]) if cand else None
        per_segment.append({
            "blue_segment": s["id"], "signal_layer": s["layerId"],
            "nearest_gnd_via_id": best["gnd_via_id"] if best else None,
            "distance_mil": best["point_to_segment_mil"] if best else None,
            "distance_mm": best["point_to_segment_mm"] if best else None,
        })
    return {"matrix": matrix, "per_gnd_via": per_via, "per_blue_segment": per_segment,
            "all_a2_distances_consistent": all(x["a2_distance_consistent"] for x in per_via)}


def handoff_via_distances(a2):
    gnd = [v for v in a2["adjacent_vias"] if v.get("is_ground") is True]
    rows = []
    for h in a2["blue"]["vias"]:
        c = h["center"]
        dists = [{"gnd_via_id": g["id"], "center": g["center"],
                  "distance_mil": round(math.hypot(c[0] - g["center"][0], c[1] - g["center"][1]), 4)}
                 for g in gnd]
        best = min(dists, key=lambda x: x["distance_mil"]) if dists else None
        rows.append({"blue_layer_change_via_id": h["id"], "center": c,
                     "nearest_stitching_via": best, "all_stitching_via_distances": dists})
    return rows


def analyze(a2, gnd_ref, chain):
    cov = coverage_analysis(a2)
    gnd = gnd_via_distances(a2)
    handoffs = handoff_via_distances(a2)
    baseline = load(ROOT / BINDINGS["baseline"])
    verdict = {
        "reference_plane_stitching_topology": (
            "CONNECTED_1_COMPONENT_MODEL_ASSUMPTION" if gnd_ref["topologically_connected"]
            else "DISCONNECTED"),
        "direct_projection_continuity": (
            "DEGRADED" if cov["weighted_covered_ratio"] is not None and cov["weighted_covered_ratio"] < 0.75
            else "NOT_DEGRADED_BY_THIS_METRIC"),
        "dedicated_blue_return_via": (
            "PRESENT" if gnd_ref["dedicated_blue_return_via_count"] > 0 else "NONE_PROVEN"),
        "overall": ("TOPOLOGY_REACHABLE_DIRECT_PROJECTION_DEGRADED_NOT_RETURN_PROOF"
                    if gnd_ref["topologically_connected"] else "REFERENCE_PLANE_TOPOLOGY_DISCONNECTED"),
    }
    return {
        "schema": "a2-topology-reachability-v1",
        "utc": datetime.now(timezone.utc).isoformat(),
        "scope": "纯几何/拓扑可达性分析，输入唯一真源为 A2 stage_a_geometry.json",
        "markers": ["GEOMETRY_TOPOLOGY_ANALYSIS_ONLY_NOT_EVIDENCE", "NOT_EVIDENCE", "NOT_FIELD_SOLVE",
                    "NOT_RETURN_CURRENT_PROOF", "NOT_MEASUREMENT", "DOES_NOT_CLOSE_A3_OR_STAGE_B"],
        "signal_chain": chain,
        "reference_plane_graph": gnd_ref,
        "direct_projection_coverage": cov,
        "gnd_stitching_via_distances": gnd,
        "layer_change_via_to_stitching_via": handoffs,
        "baseline_consistency": {
            "loops_mentioning_blue": baseline["anchors"]["loops_mentioning_blue"],
            "loops_all_are_power_decoupling": len(baseline["anchors"]["loops_mentioning_blue"]) == 0,
            "no_dedicated_blue_return_loop_in_evidence": len(baseline["anchors"]["loops_mentioning_blue"]) == 0,
            "gnd_area_mm2": baseline["anchors"]["gnd_area_mm2"],
            "a2_gnd_area_mm2": a2["reference_plane_gaps"]["gnd_area_mm2"],
            "gnd_area_consistent": baseline["anchors"]["gnd_area_mm2"] == a2["reference_plane_gaps"]["gnd_area_mm2"],
        },
        "verdict": verdict,
        "interpretation_limits": [
            "参考面 1 个连通分量只表示双面 GND 铺铜经 3 个缝合过孔在拓扑上相连（用户结构口径的模型假设），不证明高频回流或低阻抗。",
            "直接投影覆盖率是 A2 铺铜轮廓与 BLUE 中心线的相交长度比；A2 未记录缺口落在每段的具体哪一端，故不推断过孔处是否位于缺口内。",
            "点到线段距离是几何最近距离，不等于回流路径长度、回路电感或回流阻抗；不构造绕行代价/路径长度代理量。",
            "3 个 GND 缝合过孔的 proven_return_for_blue 均为 false，基线 loops_mentioning_blue 为空，故本分析不认定任何 BLUE 专用回流过孔。",
            "本分析不调用 validate_solve_result、不写 solve_result.json、不产生场量，也不关闭 A3 或阶段 B。",
        ],
    }


def validate_bindings(root=ROOT):
    got = {k: sha(Path(root) / v) for k, v in BINDINGS.items()}
    errors = []
    for k, want in EXPECTED_SHA.items():
        if got[k] != want:
            errors.append(f"{k}_sha_drift: expected {str(want)[:12]} got {str(got[k])[:12]}")
    if any(v is None for v in got.values()):
        errors.append("missing_bound_input")
    return {"paths": dict(BINDINGS), "sha256": got, "ok": not errors}, errors


def check_redlines(report, root=ROOT):
    errors = []
    skel = load(Path(root) / BINDINGS["a3_b_skeleton"])
    gate = load(Path(root) / BINDINGS["stage_abc_gate"])
    ready = load(Path(root) / BINDINGS["p1_readiness"])
    if skel["a3_excitation_and_boundaries"]["filled_values"] != 0:
        errors.append("a3_skeleton_filled")
    if gate["stage_abc_admitted"] is not False or gate["can_enter_p1_3"] is not False:
        errors.append("stage_abc_prematurely_admitted")
    if ready["release_line"]["verdict"] != "BLOCKED":
        errors.append("release_line_prematurely_ready")
    if ready["development_line"]["verdict"] != "READY_FOR_OFFLINE_DEVELOPMENT":
        errors.append("development_line_drift")
    if (HERE / "solve_result.json").is_file():
        errors.append("forbidden_solve_result_file")
    for m in ("NOT_FIELD_SOLVE", "NOT_RETURN_CURRENT_PROOF", "NOT_EVIDENCE"):
        if m not in report["markers"]:
            errors.append(f"missing_marker_{m}")
    if report["verdict"]["dedicated_blue_return_via"] == "PRESENT":
        errors.append("unproven_dedicated_return_via_claim")
    return errors


def build(root=ROOT):
    bindings, errors = validate_bindings(root)
    a2 = load(Path(root) / BINDINGS["a2_geometry"])
    if a2.get("errors"):
        errors.append("a2_errors_nonempty")
    if a2.get("pcb_sha256") != EXPECTED_SHA["pcb"]:
        errors.append("a2_pcb_sha_drift")
    chain = signal_chain(a2)
    if not chain["is_single_simple_path"]:
        errors.append("blue_signal_chain_not_simple_path")
    if not chain["length_self_consistent"]:
        errors.append("blue_length_self_inconsistent")
    gnd_ref = reference_plane_graph(a2)
    if not gnd_ref["topologically_connected"]:
        errors.append("reference_plane_disconnected")
    cov = coverage_analysis(a2)
    gnd = gnd_via_distances(a2)
    if not cov["gap_total_consistent"] or not all(r["cover_plus_gap_consistent"] for r in cov["segments"]):
        errors.append("coverage_self_inconsistent")
    if not gnd["all_a2_distances_consistent"]:
        errors.append("a2_gnd_via_distance_inconsistent")
    report = analyze(a2, gnd_ref, chain)
    errors.extend(check_redlines(report, root))
    report["binding_chain"] = bindings
    report["errors"] = errors
    return report, errors


def summary_sha(report):
    payload = {k: report[k] for k in ("signal_chain", "reference_plane_graph",
                                      "direct_projection_coverage", "gnd_stitching_via_distances",
                                      "layer_change_via_to_stitching_via", "verdict")}
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def self_test():
    report, errs = build()
    cases = []
    add = lambda name, ok, detail="": cases.append({"id": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    add("baseline_no_errors", not errs, ",".join(errs))
    a2 = load(ROOT / BINDINGS["a2_geometry"])
    add("signal_chain_single_simple_path", report["signal_chain"]["is_single_simple_path"])
    add("signal_chain_5_segments_2_vias_2_terminals",
        len(report["signal_chain"]["ordered_chain"]) == 9 and
        sum(1 for n in report["signal_chain"]["ordered_chain"] if n["type"] == "segment") == 5 and
        sum(1 for n in report["signal_chain"]["ordered_chain"] if n["type"] == "blue_layer_change_via") == 2)
    add("signal_chain_order", [n["node"][:8] for n in report["signal_chain"]["ordered_chain"]
                               if n["type"] == "segment"] == ["fa009a02", "0fc33c36", "29ebc9cc", "abf926da", "ceec212c"])
    add("handoff_positions", len(report["signal_chain"]["layer_change_vias"]) == 2 and
        all(h["switches_signal_layer"] for h in report["signal_chain"]["layer_change_vias"]))
    add("reference_plane_1_component", report["reference_plane_graph"]["component_count"] == 1 and
        report["reference_plane_graph"]["stitching_via_count"] == 3)
    add("a2_gnd_via_distances_reproduced", report["gnd_stitching_via_distances"]["all_a2_distances_consistent"])
    add("coverage_gap_reproduced", report["direct_projection_coverage"]["gap_total_consistent"] and
        abs(report["direct_projection_coverage"]["total_gap_mm"] - 6.747318) < 1e-5)
    want_ratio = (sum(r["covered_length_mil"] for r in a2["reference_plane_gaps"]["segments"]) /
                  sum(s["length_mil"] for s in a2["blue"]["segments"]))
    add("direct_projection_degraded", report["verdict"]["direct_projection_continuity"] == "DEGRADED" and
        abs(report["direct_projection_coverage"]["weighted_covered_ratio"] - want_ratio) < 1e-6)
    add("weakest_segment_s3", report["direct_projection_coverage"]["longest_gap_segment"] == "29ebc9cc7e14bc45" and
        report["direct_projection_coverage"]["class_counts"]["DIRECT_WEAK"] == 1)
    add("no_proven_blue_return_via", report["reference_plane_graph"]["dedicated_blue_return_via_count"] == 0 and
        report["baseline_consistency"]["loops_all_are_power_decoupling"])
    add("verdict_scope", report["verdict"]["overall"] == "TOPOLOGY_REACHABLE_DIRECT_PROJECTION_DEGRADED_NOT_RETURN_PROOF")

    def neg(name, mutate, expect):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for rel in BINDINGS.values():
                src, dst = ROOT / rel, root / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(src.read_bytes())
            mutate(root)
            _, e = build(root)
            add("reject_" + name, any(expect in x for x in e), ",".join(e)[:160])

    def edit_a2(root, fn):
        p = root / BINDINGS["a2_geometry"]
        d = load(p)
        fn(d)
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    neg("pcb_sha_drift", lambda r: (r / BINDINGS["pcb"]).write_bytes((r / BINDINGS["pcb"]).read_bytes() + b"X"),
        "pcb_sha_drift")
    neg("missing_gnd_stitching_via", lambda r: edit_a2(
        r, lambda d: d["adjacent_vias"].__setitem__(slice(None),
            [v for v in d["adjacent_vias"] if not v.get("is_ground")])),
        "reference_plane_disconnected")
    neg("gnd_via_relabel_non_gnd", lambda r: edit_a2(
        r, lambda d: [v.update(netName="3V3", is_ground=False)
                      for v in d["adjacent_vias"] if v.get("is_ground")]),
        "reference_plane_disconnected")
    neg("covered_ratio_tamper", lambda r: edit_a2(
        r, lambda d: d["reference_plane_gaps"]["segments"][0].update(covered_length_mil=1.0)),
        "coverage_self_inconsistent")
    neg("gap_total_tamper", lambda r: edit_a2(
        r, lambda d: d["reference_plane_gaps"].update(total_gap_length_mm=9.999)),
        "coverage_self_inconsistent")
    tampered = json.loads(json.dumps(a2))
    next(v for v in tampered["adjacent_vias"] if v["id"] == "35636d884e0dbed9")["center"] = [1127, 1340]
    add("reject_gnd_via_coord_drift", not gnd_via_distances(tampered)["all_a2_distances_consistent"])
    neg("blue_segment_coord_tamper", lambda r: edit_a2(
        r, lambda d: d["blue"]["segments"][0].update(end=[1200, 1361])),
        "blue_signal_chain_not_simple_path")
    neg("blue_length_tamper", lambda r: edit_a2(
        r, lambda d: d["blue"].update(total_length_mil=999.0)),
        "blue_length_self_inconsistent")
    neg("delete_blue_segment", lambda r: edit_a2(
        r, lambda d: d["blue"]["segments"].pop()),
        "blue_length_self_inconsistent")
    neg("a3_skeleton_filled", lambda r: (r / BINDINGS["a3_b_skeleton"]).write_text(
        json.dumps({**load(r / BINDINGS["a3_b_skeleton"]),
                    "a3_excitation_and_boundaries": {**load(r / BINDINGS["a3_b_skeleton"])["a3_excitation_and_boundaries"],
                                                     "filled_values": 1}}, ensure_ascii=False), encoding="utf-8"),
        "a3_skeleton_filled")
    neg("stage_abc_premature", lambda r: (r / BINDINGS["stage_abc_gate"]).write_text(
        json.dumps({**load(r / BINDINGS["stage_abc_gate"]), "stage_abc_admitted": True}, ensure_ascii=False),
        encoding="utf-8"),
        "stage_abc_prematurely_admitted")
    neg("release_line_premature", lambda r: (r / BINDINGS["p1_readiness"]).write_text(
        json.dumps({**load(r / BINDINGS["p1_readiness"]),
                    "release_line": {**load(r / BINDINGS["p1_readiness"])["release_line"], "verdict": "READY"}},
                   ensure_ascii=False), encoding="utf-8"),
        "release_line_prematurely_ready")
    neg("a2_pcb_hash_field_tamper", lambda r: edit_a2(
        r, lambda d: d.update(pcb_sha256="0" * 64)),
        "a2_pcb_sha_drift")
    neg("waiver_tamper", lambda r: (r / BINDINGS["waiver"]).write_text("WAIVED", encoding="utf-8"),
        "waiver_sha_drift")

    out = {"schema": "a2-topology-reachability-probes-v1", "scope": "unmutated baseline + isolated sandbox mutations",
           "passed": sum(1 for c in cases if c["status"] == "PASS"), "total": len(cases), "cases": cases}
    dump_json(HERE / "topology_probes.json", out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        r = self_test()
        print(f"probes {r['passed']}/{r['total']} {'PASS' if r['passed'] == r['total'] else 'FAIL'}")
        return 0 if r["passed"] == r["total"] else 1
    report, errs = build()
    report["analysis_sha256"] = summary_sha(report)
    if not args.verify_only:
        dump_json(HERE / "topology_reachability.json", report)
        verdict = {
            "schema": "a2-topology-reachability-verdict-v1",
            "utc": report["utc"],
            "verdict": report["verdict"]["overall"],
            "markers": report["markers"],
            "analysis_sha256": report["analysis_sha256"],
            "binding_chain_ok": report["binding_chain"]["ok"],
            "errors": errs,
        }
        dump_json(HERE / "verdict.json", verdict)
    print("verdict:", report["verdict"]["overall"])
    print("chain_simple:", report["signal_chain"]["is_single_simple_path"],
          "| gnd_components:", report["reference_plane_graph"]["component_count"],
          "| weighted_covered_ratio:", report["direct_projection_coverage"]["weighted_covered_ratio"],
          "| gap_mm:", report["direct_projection_coverage"]["total_gap_mm"])
    print("errors:", errs)
    return 0 if not errs else 1


if __name__ == "__main__":
    raise SystemExit(main())
