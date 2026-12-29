"""A2 BLUE 回流几何诊断汇总（只读串联四份已落盘证据，定位几何薄弱环节）。

串联：拓扑可达性 → 缺口区间 → 假设性缝合过孔敏感性 → 192 候选距离排序。
只做证据交叉核对与几何薄弱环节定位，不重算场量、不重铺铜、不写回 PCB、不证明回流。
"""
import argparse
import copy
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNS = ROOT / "runs/P0-Pulse-R2-BLUE"
A2_DIR = RUNS / "20261223-0920-p1-2-stage-a"
TOOLS = ROOT / "contest/BoardCraft/tools"

BINDINGS = {
    "a2_pcb": RUNS / "20261222-2046-v07-v09/pcb/PCB1.epcb2",
    "a2_geometry": A2_DIR / "stage_a_geometry.json",
    "topology": RUNS / "20261224-2310-p1-2-a2-topology-reachability/topology_reachability.json",
    "gap_intervals": RUNS / "20261225-0845-p1-2-a2-gap-intervals/gap_intervals.json",
    "stitching_sensitivity": RUNS / "20261225-0910-p1-2-stitching-sensitivity/stitching_sensitivity.json",
    "candidate_ranking": RUNS / "20261225-1042-p1-2-candidate-distance-ranking/candidate_ranking.json",
    "pulse_geometry": TOOLS / "pulse_geometry.py",
    "contest_pins": TOOLS / "contest_pins.py",
    "a2_script": A2_DIR / "stage_a_geometry.py",
}
MARKERS = [
    "A2_RETURN_GEOMETRY_DIAGNOSIS_SUMMARY_NOT_EVIDENCE",
    "GEOMETRY_TOPOLOGY_ANALYSIS_ONLY_NOT_EVIDENCE",
    "NOT_EVIDENCE",
    "NOT_FIELD_SOLVE",
    "NOT_RETURN_CURRENT_PROOF",
    "NOT_DRC_OR_DFM_APPROVAL",
    "DOES_NOT_MODIFY_PCB_OR_CLOSE_A3_OR_STAGE_B",
]
FORBIDDEN_PHRASES = ("return current proof", "回流已证明", "覆盖率提升",
                     "coverage improved", "DRC 通过", "场量实测")
EPS = 1e-3


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bindings():
    return {k: sha(p) for k, p in BINDINGS.items()}


def load():
    d = {k: json.loads(p.read_text(encoding="utf-8")) for k, p in BINDINGS.items()
         if p.suffix == ".json" and k != "a2_pcb"}
    return d


def consistency_checks(d, bnd):
    """上游证据链交叉核对：逐项给出可判定布尔值与数值依据。"""
    topo, gaps, sens, rank = d["topology"], d["gap_intervals"], d["stitching_sensitivity"], d["candidate_ranking"]
    bm = sens["baseline"]["metric"]
    gc = gaps["summary"]
    tp = topo["direct_projection_coverage"]
    checks = {}

    def add(name, ok, detail):
        checks[name] = {"ok": bool(ok), "detail": str(detail)}

    add("upstream_errors_empty",
        all(not d[k].get("errors") for k in ("topology", "gap_intervals", "stitching_sensitivity", "candidate_ranking")),
        {k: len(d[k].get("errors", [])) for k in ("topology", "gap_intervals", "stitching_sensitivity", "candidate_ranking")})
    add("topology_binding_chain_ok", topo["binding_chain"]["ok"] is True, topo["binding_chain"]["ok"])
    add("upstream_bindings_match_frozen",
        all(all(bnd.get(k) == v for k, v in d[n].get("bindings_sha256", {}).items())
            for n in ("gap_intervals", "stitching_sensitivity", "candidate_ranking"))
        and all(bnd[k] == v for k, v in topo["binding_chain"]["sha256"].items() if k in bnd),
        "gaps/sens/rank/topology 绑定 SHA 与当前冻结真源逐项一致")
    add("v1_v2_distances_consistent",
        abs(topo["layer_change_via_to_stitching_via"][0]["nearest_stitching_via"]["distance_mil"] - bm["v1_nearest_gnd_via_mil"]) < EPS
        and abs(topo["layer_change_via_to_stitching_via"][1]["nearest_stitching_via"]["distance_mil"] - bm["v2_nearest_gnd_via_mil"]) < EPS
        and abs(rank["anchors"]["baseline_v1_nearest_gnd_via_mil"] - bm["v1_nearest_gnd_via_mil"]) < EPS
        and abs(rank["anchors"]["baseline_v2_nearest_gnd_via_mil"] - bm["v2_nearest_gnd_via_mil"]) < EPS,
        f"V1={bm['v1_nearest_gnd_via_mil']} / V2={bm['v2_nearest_gnd_via_mil']} mil")
    add("covered_ratio_consistent",
        abs(tp["weighted_covered_ratio"] - gc["weighted_covered_ratio"]) < 1e-6
        and abs(sens["baseline"]["opposite_plane_covered_ratio_unchanged"] - gc["weighted_covered_ratio"]) < 1e-6,
        gc["weighted_covered_ratio"])
    add("total_gap_consistent",
        abs(tp["total_gap_mm"] - gc["gap_length_mm"]) < 1e-5
        and abs(tp["total_gap_mm"] - gc["a2_total_gap_length_mm"]) < 1e-5,
        f"topology={tp['total_gap_mm']} / gaps={gc['gap_length_mm']} / A2={gc['a2_total_gap_length_mm']} mm")
    add("gnd_pour_area_consistent",
        all(abs(sens["baseline"]["gnd_pour_area_mm2"][str(k)] - topo["baseline_consistency"]["gnd_area_mm2"][str(k)]) < 0.002
            for k in (1, 2)),
        sens["baseline"]["gnd_pour_area_mm2"])
    add("candidate_pool_consistent",
        sens["candidate_pool"]["count"] == rank["candidate_pool"]["all_geometry_non_overlapping"]
        and sens["candidate_pool"]["both_layer_gnd_count"] == rank["candidate_pool"]["both_layer_gnd_feasible"]
        and len(rank["ranking"]) == rank["candidate_pool"]["both_layer_gnd_feasible"],
        f"{sens['candidate_pool']['count']} -> {sens['candidate_pool']['both_layer_gnd_count']}")
    add("top3_matches_ranking",
        [r["id"] for r in rank["top3_nearest"]] == [r["id"] for r in rank["ranking"][:3]],
        [r["id"] for r in rank["top3_nearest"]])
    add("shared_key_point_present",
        [1520.0, 1484.0] in [s["added_candidate"]["center"]
                             for s in sens["objectives"]["MINIMAX_LAYER_CHANGE"]]
        and [1520.0, 1484.0] in [s["added_candidate"]["center"]
                                 for s in sens["objectives"]["MINIMAX_ROUTE_COVERAGE"]],
        "[1520.0, 1484.0]")
    add("blue_route_length_consistent",
        abs(topo["signal_chain"]["total_length_mil"] - gc["total_length_mil"]) < 1e-3
        and topo["signal_chain"]["length_self_consistent"] is True,
        f"{gc['total_length_mil']} mil")
    add("no_dedicated_blue_return_via",
        topo["reference_plane_graph"]["dedicated_blue_return_via_count"] == 0,
        topo["reference_plane_graph"]["dedicated_blue_return_via_count"])
    upstream_core = {k: {kk: vv for kk, vv in v.items() if kk != "interpretation_limits"}
                     for k, v in (("topology", topo), ("gap_intervals", gaps),
                                  ("stitching_sensitivity", sens), ("candidate_ranking", rank))}
    add("no_forbidden_phrases",
        not any(p in json.dumps(upstream_core, ensure_ascii=False).lower() for p in FORBIDDEN_PHRASES),
        "上游证据正文无越界措辞（排除各文件 interpretation_limits 中的否定句）")
    add("no_solve_result_written", not (HERE / "solve_result.json").exists(), "solution artifact absent")
    return checks


def weaknesses(d):
    """按严重度排序的 BLUE 回流几何薄弱环节清单（均来自上游实测字段，不推断场量）。"""
    topo, gaps, sens, rank = d["topology"], d["gap_intervals"], d["stitching_sensitivity"], d["candidate_ranking"]
    bm = sens["baseline"]["metric"]
    gc = gaps["summary"]
    tp = topo["direct_projection_coverage"]
    seg_by_id = {s["blue_segment"]: s for s in tp["segments"]}
    per_seg_gnd = {s["blue_segment"]: s for s in topo["gnd_stitching_via_distances"]["per_blue_segment"]}
    gnd_proj = {g["gnd_via_id"]: g for g in gaps["gnd_stitching_via_projections"]}
    lc = topo["layer_change_via_to_stitching_via"]
    v1, v2 = lc[0], lc[1]
    longest_chain = max(gaps["continuous_gap_chains"], key=lambda c: c["length_mil"])
    weak_seg = seg_by_id[tp["longest_gap_segment"]]
    misaligned_gnd = "35636d884e0dbed9"
    return [
        {
            "id": "W1", "severity": "CRITICAL_GEOMETRY_BOTTLENECK",
            "title": "V2 换层点是最差 minimax 瓶颈，且相邻段端点中心线全为 GAP",
            "location": {"via_id": v2["blue_layer_change_via_id"], "center": v2["center"],
                         "layer_change": "L2 -> L1", "adjacent_segment": "ceec212c4a4e5b79"},
            "metrics": {"nearest_gnd_via_mil": bm["v2_nearest_gnd_via_mil"],
                        "minimax_layer_change_mil": bm["minimax_layer_change_mil"],
                        "adjacent_segment_covered_ratio": seg_by_id["ceec212c4a4e5b79"]["covered_ratio"],
                        "adjacent_segment_nearest_gnd_via_mil": per_seg_gnd["ceec212c4a4e5b79"]["distance_mil"]},
            "evidence_refs": ["topology.layer_change_via_to_stitching_via[1]",
                              "gap_intervals.layer_change_via_coverage[1]",
                              "stitching_sensitivity.baseline.metric"],
            "interpretation": "换层点处没有专用回流过孔；415.0301 mil 为现有 3 颗 GND 过孔中的最近距离，不是回流路径长度或阻抗。",
        },
        {
            "id": "W2", "severity": "LONGEST_SEGMENT_GAP",
            "title": "BLUE 段 29ebc9cc 直接投影覆盖率最低（唯一 DIRECT_WEAK），含最长同参考层连续缺口链",
            "location": {"segment_id": tp["longest_gap_segment"], "signal_layer": weak_seg["signal_layer"],
                         "reference_node": weak_seg["reference_node"],
                         "longest_chain_arc_interval_mil": longest_chain["arc_interval_mil"],
                         "longest_chain_reference_layer": longest_chain["reference_layer"]},
            "metrics": {"segment_gap_mil": weak_seg["gap_length_mil"],
                        "segment_gap_mm": weak_seg["gap_length_mm"],
                        "segment_covered_ratio": weak_seg["covered_ratio"],
                        "direct_projection_class": weak_seg["direct_projection_class"],
                        "longest_continuous_chain_mil": longest_chain["length_mil"],
                        "longest_continuous_chain_mm": longest_chain["length_mm"],
                        "nearest_gnd_via_mil": per_seg_gnd[tp["longest_gap_segment"]]["distance_mil"]},
            "evidence_refs": ["topology.direct_projection_coverage.segments[2]",
                              "gap_intervals.continuous_gap_chains"],
            "interpretation": "段内缺口 134.1199 mil 与同参考层连续缺口链 108.023 mil 口径不同（后者不跨换层合并），两者均属中心线几何投影，不代表缺口在段内的场分布。",
        },
        {
            "id": "W3", "severity": "LAYER_CHANGE_WITHOUT_DEDICATED_RETURN",
            "title": "V1 换层点相邻段端点中心线亦全为 GAP，两换层点均无 BLUE 专用回流过孔",
            "location": {"via_id": v1["blue_layer_change_via_id"], "center": v1["center"],
                         "layer_change": "L1 -> L2", "arc_position_ratio": 0.358067},
            "metrics": {"nearest_gnd_via_mil": bm["v1_nearest_gnd_via_mil"],
                        "dedicated_blue_return_via_count": topo["reference_plane_graph"]["dedicated_blue_return_via_count"],
                        "adjacent_segment_endpoints_all_gap": gc["layer_change_via_any_adjacent_gap"]},
            "evidence_refs": ["topology.layer_change_via_to_stitching_via[0]",
                              "topology.reference_plane_graph", "gap_intervals.layer_change_via_coverage"],
            "interpretation": "双面 GND 铜经 3 颗缝合过孔拓扑连通仅为用户结构口径的模型假设，不证明高频回流或低阻抗。",
        },
        {
            "id": "W4", "severity": "EXISTING_STITCHING_MISALIGNED",
            "title": "现有最近 GND 过孔投影落在 BLUE 缺口内，沿线最疏点 443.0011 mil",
            "location": {"gnd_via_id": misaligned_gnd, "center": gnd_proj[misaligned_gnd]["center"],
                         "projection_point": gnd_proj[misaligned_gnd]["projection_point"],
                         "projection_arc_mil": gnd_proj[misaligned_gnd]["arc_position_mil"]},
            "metrics": {"gnd_projection_state": gc["gnd_projection_states"][misaligned_gnd],
                        "gnd_distance_to_blue_mil": gnd_proj[misaligned_gnd]["distance_to_blue_centerline_mil"],
                        "route_max_nearest_mil": bm["route_max_nearest_mil"],
                        "route_mean_nearest_mil": bm["route_mean_nearest_mil"],
                        "route_sample_count": bm["route_sample_count"]},
            "evidence_refs": ["gap_intervals.gnd_stitching_via_projections",
                              "stitching_sensitivity.baseline.metric"],
            "interpretation": "另两颗 GND 过孔投影落在开放端 (1200,1237) 且为 COVERED；现有过孔位置并非针对 BLUE 换层回流布置。",
        },
        {
            "id": "W5", "severity": "REFERENCE_CONTINUITY_DEGRADED",
            "title": "对面层 GND 直接投影连续性整体降级，无 DIRECT_CONTINUOUS 段",
            "location": {"segment_count": gc["segment_count"], "continuous_gap_chain_count": gc["continuous_gap_chain_count"]},
            "metrics": {"weighted_covered_ratio": gc["weighted_covered_ratio"],
                        "total_gap_mil": gc["gap_length_mil"], "total_gap_mm": gc["gap_length_mm"],
                        "class_counts": tp["class_counts"]},
            "evidence_refs": ["topology.direct_projection_coverage", "gap_intervals.summary"],
            "interpretation": "4 段 DIRECT_PARTIAL + 1 段 DIRECT_WEAK、0 段 DIRECT_CONTINUOUS；仅描述铺铜与中心线的几何相交。",
        },
    ]


def improvement_sensitivity(d):
    sens, rank = d["stitching_sensitivity"], d["candidate_ranking"]
    shared = [1520.0, 1484.0]
    return {
        "scope": "假设性新增 GND 缝合过孔的几何邻近度敏感性；不是布局建议、不重铺铜、不证明回流改善",
        "candidate_pool": {"geometry_non_overlapping": sens["candidate_pool"]["count"],
                           "both_layer_gnd_feasible": sens["candidate_pool"]["both_layer_gnd_count"]},
        "objective_a_minimax_layer_change": [
            {"added_count": s["added_count"], "center": s["added_candidate"]["center"],
             "minimax_layer_change_mil": s["metric"]["minimax_layer_change_mil"],
             "route_max_nearest_mil": s["metric"]["route_max_nearest_mil"]}
            for s in sens["objectives"]["MINIMAX_LAYER_CHANGE"]],
        "objective_b_minimax_route_coverage": [
            {"added_count": s["added_count"], "center": s["added_candidate"]["center"],
             "minimax_layer_change_mil": s["metric"]["minimax_layer_change_mil"],
             "route_max_nearest_mil": s["metric"]["route_max_nearest_mil"]}
            for s in sens["objectives"]["MINIMAX_ROUTE_COVERAGE"]],
        "shared_key_point": shared,
        "shared_key_point_distance_to_v2_mil": 30.0,
        "distance_ranking_top3": rank["top3_nearest"],
        "tie_group_at_min_mil": rank["tie_group_at_min_mil"],
        "covered_ratio_unchanged": sens["baseline"]["opposite_plane_covered_ratio_unchanged"],
        # 注意：上游 objectives[].delta_target_mil 是相对上一步的增量；此处按相对基线总变化计算
        "delta_minimax_mil": round(sens["objectives"]["MINIMAX_LAYER_CHANGE"][-1]["metric"]["minimax_layer_change_mil"]
                                   - sens["baseline"]["metric"]["minimax_layer_change_mil"], 4),
        "delta_route_max_mil": round(sens["objectives"]["MINIMAX_ROUTE_COVERAGE"][-1]["metric"]["route_max_nearest_mil"]
                                     - sens["baseline"]["metric"]["route_max_nearest_mil"], 4),
        "unfiltered_reference_note": sens["unfiltered_note"],
    }


def build(d, bnd):
    checks = consistency_checks(d, bnd)
    bm = d["stitching_sensitivity"]["baseline"]["metric"]
    gc = d["gap_intervals"]["summary"]
    tp = d["topology"]["direct_projection_coverage"]
    per_seg_gnd = {s["blue_segment"]: s for s in d["topology"]["gnd_stitching_via_distances"]["per_blue_segment"]}
    seg_profile = []
    for s in tp["segments"]:
        sid = s["blue_segment"]
        seg_profile.append({
            "blue_segment": sid, "signal_layer": s["signal_layer"],
            "reference_node": s["reference_node"], "length_mil": s["segment_length_mil"],
            "covered_ratio": s["covered_ratio"], "gap_mil": s["gap_length_mil"],
            "gap_mm": s["gap_length_mm"], "class": s["direct_projection_class"],
            "nearest_gnd_via_mil": per_seg_gnd[sid]["distance_mil"],
        })
    out = {
        "schema": "p1-2-a2-return-geometry-diagnosis-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": "A2 BLUE 回流几何诊断汇总：只读串联四份已落盘证据，定位 V1/V2 与沿线几何薄弱环节",
        "markers": MARKERS,
        "bindings_sha256": bnd,
        "evidence_chain": [
            {"step": i + 1, "key": k, "sha256": bnd[k], "schema": d[k]["schema"],
             "verdict": (d[k]["verdict"]["overall"] if isinstance(d[k]["verdict"], dict) else d[k]["verdict"]),
             "utc": d[k]["utc"], "errors": len(d[k].get("errors", []))}
            for i, k in enumerate(("topology", "gap_intervals", "stitching_sensitivity", "candidate_ranking"))],
        "diagnosis_basis": {
            "unique_geometry_source": d["topology"]["scope"],
            "blue_route": {k: d["topology"]["signal_chain"][k] for k in
                           ("junction_count", "is_single_simple_path", "open_endpoints",
                            "layer_change_vias", "length_by_layer_mil", "total_length_mil", "total_length_mm")},
            "reference_plane_topology": {k: d["topology"]["reference_plane_graph"][k] for k in
                                         ("model_assumption", "stitching_via_count", "component_count",
                                          "topologically_connected", "dedicated_blue_return_via_count")},
            "baseline_metrics": bm,
            "gnd_pour_area_mm2": d["stitching_sensitivity"]["baseline"]["gnd_pour_area_mm2"],
            "covered_ratio_unchanged": gc["weighted_covered_ratio"],
        },
        "segment_profile": seg_profile,
        "weaknesses": weaknesses(d),
        "improvement_sensitivity": improvement_sensitivity(d),
        "consistency_checks": checks,
        "verdict": "A2_RETURN_GEOMETRY_DIAGNOSIS_SUMMARY_NOT_EVIDENCE",
        "interpretation_limits": [
            "本汇总只串联既有几何/拓扑证据，不重跑 EDA、不重铺铜、不产生场量、不调 validate_solve_result、不写 solve_result.json。",
            "换层点与沿线最近 GND 过孔距离是几何邻近度，不是回流路径长度、回路电感、阻抗或电流密度。",
            "参考面 1 个连通分量只表示双面 GND 铺铜经 3 颗缝合过孔在拓扑上相连（用户结构口径的模型假设），不证明高频回流或低阻抗。",
            "新增缝合过孔不改变已铺铜多边形，对面层 GND 覆盖比例 0.522903 不变；不声称覆盖率提升。",
            "17/24 mil 为铜盘几何不相交条件，两面 GND 覆盖仅按中心点 within 判定；未计焊盘重叠、热焊盘、阻焊、DRC/DFM 与真实电气连接。",
            "所有假设性候选点均不写回 PCB、不作为布局建议；阶段 A/B/C、生产 HOLD、U2 blocked 与不排名状态均不变。",
        ],
        "errors": [],
    }
    out["errors"] = validate(out, d, bnd)
    return out


def validate(out, d, bnd):
    """只读校验：交叉核对、薄弱环节与汇总口径一旦被篡改必须检出。"""
    errs = []
    checks = out.get("consistency_checks", {})
    if len(checks) != 14:
        errs.append(f"consistency check count {len(checks)} != 14")
    for k, v in checks.items():
        if not isinstance(v, dict) or not v.get("ok"):
            errs.append(f"consistency check failed: {k}")
    if out.get("bindings_sha256") != bnd:
        errs.append("bindings drift detected")
    ws = out.get("weaknesses", [])
    if [w["id"] for w in ws] != ["W1", "W2", "W3", "W4", "W5"]:
        errs.append("weakness list ids/order mismatch")
    if ws and ws[0]["metrics"]["nearest_gnd_via_mil"] != d["stitching_sensitivity"]["baseline"]["metric"]["v2_nearest_gnd_via_mil"]:
        errs.append("W1 bottleneck distance mismatch")
    if len(out.get("segment_profile", [])) != 5:
        errs.append("segment profile must have 5 rows")
    if out.get("improvement_sensitivity", {}).get("covered_ratio_unchanged") != 0.522903:
        errs.append("covered ratio drift")
    if out.get("improvement_sensitivity", {}).get("shared_key_point") != [1520.0, 1484.0]:
        errs.append("shared key point mismatch")
    if out.get("improvement_sensitivity", {}).get("distance_ranking_top3") != d["candidate_ranking"]["top3_nearest"]:
        errs.append("top3 mismatch with upstream ranking")
    if not all(m in out.get("markers", []) for m in MARKERS):
        errs.append("markers missing")
    if out.get("verdict") != "A2_RETURN_GEOMETRY_DIAGNOSIS_SUMMARY_NOT_EVIDENCE":
        errs.append("verdict drift")
    core = {k: v for k, v in out.items() if k not in ("interpretation_limits", "markers")}
    if any(p in json.dumps(core, ensure_ascii=False).lower() for p in FORBIDDEN_PHRASES):
        errs.append("forbidden phrase present")
    if (HERE / "solve_result.json").exists():
        errs.append("solve_result.json must not exist")
    return errs


def self_test(d, bnd):
    cases = []

    def add(name, ok, detail=""):
        cases.append({"id": name, "status": "PASS" if ok else "FAIL", "detail": str(detail)[:220]})

    base = build(d, bnd)
    add("P1_base_no_errors", not base["errors"], base["errors"])
    add("P1_chain_4_steps", [e["key"] for e in base["evidence_chain"]] ==
        ["topology", "gap_intervals", "stitching_sensitivity", "candidate_ranking"])
    add("P1_all_upstream_errors_empty", all(e["errors"] == 0 for e in base["evidence_chain"]))
    add("P1_all_14_checks_ok", all(v["ok"] for v in base["consistency_checks"].values())
        and len(base["consistency_checks"]) == 14)
    add("P1_5_weaknesses_ordered", [w["id"] for w in base["weaknesses"]] == ["W1", "W2", "W3", "W4", "W5"])
    add("P1_w1_v2_bottleneck", base["weaknesses"][0]["metrics"]["nearest_gnd_via_mil"] == 415.0301)
    add("P1_w2_longest_weak_segment",
        base["weaknesses"][1]["metrics"]["segment_covered_ratio"] == 0.192049
        and base["weaknesses"][1]["metrics"]["longest_continuous_chain_mil"] == 108.023)
    add("P1_w3_v1_no_dedicated_return",
        base["weaknesses"][2]["metrics"]["nearest_gnd_via_mil"] == 147.8513
        and base["weaknesses"][2]["metrics"]["dedicated_blue_return_via_count"] == 0)
    add("P1_w4_misaligned_gnd_gap", base["weaknesses"][3]["metrics"]["gnd_projection_state"] == "GAP")
    add("P1_w5_no_direct_continuous", base["weaknesses"][4]["metrics"]["class_counts"]["DIRECT_CONTINUOUS"] == 0)
    add("P1_segment_profile_5_rows", len(base["segment_profile"]) == 5)
    add("P1_sensitivity_pool_485_192", base["improvement_sensitivity"]["candidate_pool"] ==
        {"geometry_non_overlapping": 485, "both_layer_gnd_feasible": 192})
    add("P1_sensitivity_deltas", base["improvement_sensitivity"]["delta_minimax_mil"] == -365.7798
        and base["improvement_sensitivity"]["delta_route_max_mil"] == -330.725)
    add("P1_top3_matches_upstream", base["improvement_sensitivity"]["distance_ranking_top3"] ==
        d["candidate_ranking"]["top3_nearest"])
    add("P1_coverage_unchanged", base["diagnosis_basis"]["covered_ratio_unchanged"] == 0.522903)
    add("P1_deterministic_rebuild", base["weaknesses"] == build(d, bnd)["weaknesses"])
    add("P1_markers_present", all(m in base["markers"] for m in MARKERS))
    add("P1_bindings_complete", len(base["bindings_sha256"]) == len(BINDINGS)
        and all(len(v) == 64 for v in base["bindings_sha256"].values()))
    add("P1_no_solve_result_written", not (HERE / "solve_result.json").exists())

    bad = copy.deepcopy(base)
    bad["consistency_checks"]["v1_v2_distances_consistent"]["ok"] = False
    add("N1_failed_check_rejected", any("consistency check failed" in e for e in validate(bad, d, bnd)),
        validate(bad, d, bnd))
    bad = copy.deepcopy(base)
    bad["bindings_sha256"]["a2_geometry"] = "0" * 64
    add("N2_binding_drift_rejected", any("bindings drift" in e for e in validate(bad, d, bnd)))
    bad = copy.deepcopy(base)
    bad["weaknesses"][0]["metrics"]["nearest_gnd_via_mil"] = 30.0
    add("N3_w1_tamper_rejected", any("W1 bottleneck" in e for e in validate(bad, d, bnd)))
    bad = copy.deepcopy(base)
    bad["weaknesses"].pop()
    add("N4_missing_weakness_rejected", any("weakness list" in e for e in validate(bad, d, bnd)))
    bad = copy.deepcopy(base)
    bad["segment_profile"].pop()
    add("N5_segment_row_drop_rejected", any("segment profile" in e for e in validate(bad, d, bnd)))
    bad = copy.deepcopy(base)
    bad["improvement_sensitivity"]["covered_ratio_unchanged"] = 0.99
    add("N6_coverage_claim_rejected", any("covered ratio drift" in e for e in validate(bad, d, bnd)))
    bad = copy.deepcopy(base)
    bad["improvement_sensitivity"]["distance_ranking_top3"] = []
    add("N7_top3_tamper_rejected", any("top3 mismatch" in e for e in validate(bad, d, bnd)))
    bad = copy.deepcopy(base)
    bad["markers"] = []
    bad["verdict"] = "RETURN_CURRENT_PROVED"
    add("N8_marker_and_verdict_tamper_rejected",
        any("markers missing" in e for e in validate(bad, d, bnd))
        and any("verdict drift" in e for e in validate(bad, d, bnd)))
    bad = copy.deepcopy(base)
    bad["scope"] = "回流已证明"
    add("N9_forbidden_phrase_rejected", any("forbidden phrase" in e for e in validate(bad, d, bnd)))
    bad = copy.deepcopy(d["stitching_sensitivity"])
    bad["baseline"]["opposite_plane_covered_ratio_unchanged"] = 0.99
    migrated = build({**d, "stitching_sensitivity": bad}, bnd)
    add("N10_upstream_drift_propagates", any("covered_ratio_consistent" in k and not v["ok"]
                                             for k, v in migrated["consistency_checks"].items()))

    out = {"schema": "p1-2-a2-return-geometry-diagnosis-probes-v1",
           "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "scope": "isolated in-memory copies; real PCB/evidence untouched",
           "probes": cases, "passed": sum(c["status"] == "PASS" for c in cases),
           "total": len(cases)}
    out["verdict"] = "PASS" if out["passed"] == out["total"] else "FAIL"
    return out


def write_markdown(out):
    bm = out["diagnosis_basis"]["baseline_metrics"]
    gc = out["weaknesses"][4]["metrics"]
    imp = out["improvement_sensitivity"]
    lines = [
        "# A2 BLUE 回流几何诊断汇总",
        "",
        f"**判定**：`{out['verdict']}`",
        "**标记**：" + " · ".join(f"`{m}`" for m in out["markers"]),
        "",
        "本汇总只读串联四份已落盘证据，定位 V1/V2 与沿线的几何薄弱环节；**不重算场量、不重铺铜、不证明回流路径、不声称覆盖率提升**。",
        "",
        "## 1. 证据链与一致性",
        "",
        "| 步骤 | 证据 | verdict | SHA-256 (前 12) | errors |",
        "| --- | --- | --- | --- | --- |",
    ]
    for e in out["evidence_chain"]:
        lines.append(f"| {e['step']} | `{e['key']}` | `{e['verdict']}` | `{e['sha256'][:12]}` | {e['errors']} |")
    ok_n = sum(v["ok"] for v in out["consistency_checks"].values())
    lines += [
        "",
        f"交叉一致性 **{ok_n}/{len(out['consistency_checks'])} PASS**："
        + "；".join(k for k, v in out["consistency_checks"].items() if v["ok"]),
        "",
        "## 2. 诊断基线（A2 冻结 PCB）",
        "",
        f"- BLUE 单一简单路径、5 段、总长 `{out['diagnosis_basis']['blue_route']['total_length_mil']} mil`"
        f" = `{out['diagnosis_basis']['blue_route']['total_length_mm']} mm`；"
        f"换层点 V1 `(1254,1414)` (L1→L2, 35.8067%)、V2 `(1520,1514)` (L2→L1, 91.0199%)。",
        f"- 参考面：3 颗现有 GND 缝合过孔使双面 GND 铜在用户结构口径下拓扑连通（**模型假设**），"
        f"BLUE 专用回流过孔 **{out['diagnosis_basis']['reference_plane_topology']['dedicated_blue_return_via_count']}**。",
        f"- V1 最近 GND `{bm['v1_nearest_gnd_via_mil']} mil`、V2 `{bm['v2_nearest_gnd_via_mil']} mil`、"
        f"minimax `{bm['minimax_layer_change_mil']} mil`；沿线 max `{bm['route_max_nearest_mil']}` / "
        f"mean `{bm['route_mean_nearest_mil']} mil`（{bm['route_sample_count']} 采样点）。",
        f"- 对面层 GND 直接投影加权覆盖率 `{gc['weighted_covered_ratio']}`、总缺口 `{gc['total_gap_mil']} mil`"
        f" = `{gc['total_gap_mm']} mm`；铺铜面积 `1771.498 / 2208.52 mm²`（L1/L2）。",
        "",
        "## 3. 几何薄弱环节清单（按严重度）",
        "",
        "| ID | 严重度 | 位置 | 关键指标 | 证据 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for w in out["weaknesses"]:
        loc = ", ".join(f"{k}={v}" for k, v in w["location"].items()
                        if k not in ("center", "projection_point"))
        met = ", ".join(f"{k}={v}" for k, v in w["metrics"].items())
        lines.append(f"| **{w['id']}** | `{w['severity']}` | {w['title']}；{loc} | {met} | "
                     + ", ".join(f"`{r}`" for r in w["evidence_refs"]) + " |")
    lines += ["", "### 逐段画像", "",
              "| BLUE 段 | 信号层 | 对面参考 | 长度 (mil) | 覆盖率 | 缺口 (mil / mm) | 分类 | 最近 GND 过孔 (mil) |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for s in out["segment_profile"]:
        lines.append(f"| `{s['blue_segment']}` | L{s['signal_layer']} | {s['reference_node']} | "
                     f"{s['length_mil']:.4f} | {s['covered_ratio']:.6f} | {s['gap_mil']:.4f} / {s['gap_mm']:.6f} | "
                     f"`{s['class']}` | {s['nearest_gnd_via_mil']:.4f} |")
    lines += [
        "",
        "口径提醒：`29ebc9cc` 段内缺口 `134.1199 mil` 与同参考层最长连续缺口链 `108.023 mil`（弧长 `[232.356, 340.379]`）"
        "为不同统计口径（后者不跨换层合并），并非数值冲突。",
        "",
        "## 4. 假设性改进敏感性（不是布局建议、非回流证明）",
        "",
        f"- 几何不相交候选 **{imp['candidate_pool']['geometry_non_overlapping']}** → 两面 GND 铜内可行 **{imp['candidate_pool']['both_layer_gnd_feasible']}**。",
        f"- 目标 A `MINIMAX_LAYER_CHANGE` +3 颗：`415.0301 → {imp['objective_a_minimax_layer_change'][-1]['minimax_layer_change_mil']} mil`"
        f"（相对基线 Δ `{imp['delta_minimax_mil']} mil`）；选点 " + " / ".join(
            f"`({s['center'][0]}, {s['center'][1]})`" for s in imp["objective_a_minimax_layer_change"]) + "。",
        f"- 目标 B `MINIMAX_ROUTE_COVERAGE` +3 颗：`443.0011 → {imp['objective_b_minimax_route_coverage'][-1]['route_max_nearest_mil']} mil`"
        f"（相对基线 Δ `{imp['delta_route_max_mil']} mil`）；选点 " + " / ".join(
            f"`({s['center'][0]}, {s['center'][1]})`" for s in imp["objective_b_minimax_route_coverage"]) + "。",
        f"- 两目标共同关键点 `{imp['shared_key_point']}`（距 V2 `{imp['shared_key_point_distance_to_v2_mil']} mil`，两面 GND 铜内）。",
        "- 192 点按 `min(d_V1,d_V2)` 排序最近 3 个：" + " / ".join(
            f"**{r['id']}** `({r['center'][0]:.4f}, {r['center'][1]:.4f})` {r['nearest_layer_change_mil']:.4f} mil"
            for r in imp["distance_ranking_top3"])
        + f"；最小距离 {imp['tie_group_at_min_mil']['distance_mil']:.4f} mil 上共 "
        f"{imp['tie_group_at_min_mil']['count']} 点并列（含 V1 侧 `HYP_128`、`HYP_102`）。",
        f"- 新增缝合过孔不重铺铜，对面层 GND 覆盖比例 `{imp['covered_ratio_unchanged']}` **不变**。",
        "",
        "## 5. 解释边界与红线",
        "",
    ]
    for i, lim in enumerate(out["interpretation_limits"], 1):
        lines.append(f"{i}. {lim}")
    lines += [
        "",
        "状态不变：U2 `blocked`、waive ≠ closed、生产 HOLD、不排名、分差 null、"
        "`ABC_NOT_ADMITTED` 10 项阻断、`--require-ready` 退出 2、未提交未推送。",
        "",
    ]
    (HERE / "A2_RETURN_GEOMETRY_DIAGNOSIS.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--verify-only", action="store_true")
    a = ap.parse_args()
    for p in BINDINGS.values():
        if not p.is_file():
            raise SystemExit(f"missing binding: {p}")
    d, bnd = load(), bindings()
    out = build(d, bnd)
    if a.self_test:
        probes = self_test(d, bnd)
        (HERE / "diagnosis_probes.json").write_text(
            json.dumps(probes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"self-test {probes['verdict']} {probes['passed']}/{probes['total']}")
        return 0 if probes["verdict"] == "PASS" else 1
    if not a.verify_only:
        (HERE / "a2_return_geometry_diagnosis.json").write_text(
            json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        write_markdown(out)
        (HERE / "verdict.json").write_text(json.dumps({
            "schema": "p1-2-a2-return-geometry-diagnosis-verdict-v1",
            "verdict": out["verdict"] if not out["errors"] else "FAIL",
            "markers": MARKERS, "errors": out["errors"],
            "checks_ok": sum(v["ok"] for v in out["consistency_checks"].values()),
            "checks_total": len(out["consistency_checks"]),
            "weakness_ids": [w["id"] for w in out["weaknesses"]],
            "top3": [r["id"] for r in out["improvement_sensitivity"]["distance_ranking_top3"]],
            "bindings_sha256": out["bindings_sha256"],
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("A2 return geometry diagnosis:", "OK" if not out["errors"] else out["errors"],
          "| checks", f"{sum(v['ok'] for v in out['consistency_checks'].values())}/{len(out['consistency_checks'])}",
          "| weaknesses", [w["id"] for w in out["weaknesses"]])
    return 0 if not out["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
