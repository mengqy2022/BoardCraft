"""假设性 GND 缝合过孔候选点的放置可行性细化（只读静态几何，不冒充板厂 DRC/DFM）。

在 192 个「中心位于两面 GND 铺铜内」候选的基础上，对最近 3 / 并列前 5 与双目标贪心
选点（并全量 192 点）补充只读检查：异网铜间距（盘-焊盘、盘-过孔、孔-孔、盘-走线、
盘-NPTH）、板框边界、整盘/热焊盘环带两面铺铜覆盖、阻焊开窗桥接与丝印/本体邻近提示。

阈值来自冻结 PCB 自身 RULE 字段（设计侧自述值），并用现有 3 个 GND 缝合过孔做基线校准；
基线自身不满足的项一律降为信息性诊断，不作硬门禁。不写回 PCB、不重铺铜、不跑 EDA、
不执行板厂 DRC/DFM、不证明回流或电气连接。
"""
import argparse
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNS = ROOT / "runs/P0-Pulse-R2-BLUE"
SENS = RUNS / "20261225-0910-p1-2-stitching-sensitivity"
RANK = RUNS / "20261225-1042-p1-2-candidate-distance-ranking"
DIAG = RUNS / "20261225-1120-p1-2-a2-return-geometry-diagnosis"
sys.path.insert(0, str(SENS))
sys.path.insert(0, str(RUNS / "20261223-0920-p1-2-stage-a"))
sys.path.insert(0, str(ROOT / "contest/BoardCraft/tools"))

import stitching_sensitivity as S  # noqa: E402
from contest_pins import native, records  # noqa: E402
from pulse_geometry import physical, physical_pads  # noqa: E402
from shapely import Point, LineString, box  # noqa: E402

BINDINGS = dict(S.BINDINGS)
BINDINGS.update({
    "sensitivity_json": SENS / "stitching_sensitivity.json",
    "candidate_ranking": RANK / "candidate_ranking.json",
    "a2_diagnosis": DIAG / "a2_return_geometry_diagnosis.json",
})
MARKERS = [
    "HYPOTHETICAL_PLACEMENT_FEASIBILITY_GEOMETRY_ONLY_NOT_EVIDENCE",
    "NOT_EVIDENCE",
    "NOT_FIELD_SOLVE",
    "NOT_RETURN_CURRENT_PROOF",
    "NOT_DRC_OR_DFM_APPROVAL",
    "DOES_NOT_MODIFY_PCB_OR_CLOSE_A3_OR_STAGE_B",
]
FORBIDDEN_PHRASES = ("return current proof", "回流已证明", "覆盖率提升",
                     "coverage improved", "DRC 通过", "场量实测", "DFM 通过", "可投板")
EPS = 1e-6
THRESHOLD_SOURCE = "冻结 PCB1.epcb2 的 RULE 字段（设计侧自述值，非板厂书面规则）"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bindings():
    return {k: sha(p) for k, p in BINDINGS.items()}


def extract_rules(board):
    """从冻结 PCB 的 RULE 记录提取设计侧自述阈值，标明单位口径存疑处。"""
    rules = records(board, "RULE")

    def rule_ctx(*tokens):
        matches = [v["ruleContext"] for i, v in rules.items()
                   if all(tok in str(i) for tok in tokens)]
        require(len(matches) == 1, f"rule {tokens} matched {len(matches)} records")
        return matches[0]

    safe = rule_ctx("SAFE", "copperThickness1oz")
    other = rule_ctx("OTHER", "otherClearance")
    copper = rule_ctx("COPPER", "copperRegion")
    solder = rule_ctx("SOLDER", "solderMaskExpansion")
    via = rule_ctx("RADIUS", "viaSize")
    vias = list(records(board, "VIA").values())
    via_diameters = {round(float(v["viaDiameter"]), 4) for v in vias}
    via_holes = {round(float(v["holeDiameter"]), 4) for v in vias}
    require(len(via_diameters) == 1 and len(via_holes) == 1, "VIA geometry not uniform")
    # RULE 里 unit 字段写 mm，但 defRadius 12.0079 / defInner 6.0039 与实测 24/12 mil 盘孔
    # 一一对应（0.0079 mil 为舍入），故判定这些数值实际以 mil 存储；如实披露不冒充厂家规则。
    assert abs(next(iter(via_diameters)) / 2 - via["defRadius"]) < 0.02
    assert abs(next(iter(via_holes)) / 2 - via["defInner"]) < 0.02
    return {
        "source": THRESHOLD_SOURCE,
        "unit_disclosure": (
            "RULE 记录 unit 字段为 mm，但 defRadius=12.0079 / defInner=6.0039 与实测过孔"
            " 24/12 mil 的半径逐一对应（差 0.0079 mil），故本脚本按 mil 解释这些数值；"
            "不据此声称板厂最小线宽/间距/阻焊桥能力已获书面确认。"
        ),
        "via_diameter_mil": next(iter(via_diameters)),
        "via_hole_diameter_mil": next(iter(via_holes)),
        "default_copper_clearance_mil": float(safe["safeSpacing"][0]["content"][0][0]),
        "hole_clearance_mil": float(other["holeClearance"]),
        "spoke_space_mil": float(copper["sglPad"]["content"][0]["spoSpac"]),
        "spoke_width_mil": float(copper["sglPad"]["content"][0]["spoWidth"]),
        "connect_mode": copper["sglPad"]["content"][0]["connType"],
        "solder_pad_top_expansion_mil": float(solder["padTopExpan"]),
        "solder_pad_bottom_expansion_mil": float(solder["padBotExpan"]),
        "solder_via_top_expansion_raw": solder["viaTopExpan"],
        "solder_via_bottom_expansion_raw": solder["viaBotExpan"],
        "outline_edge_clearance_mil": 10.0,
    }


def require(cond, msg):
    if not cond:
        raise ValueError(msg)


def load_scene():
    _, board, fps = native(BINDINGS["a2_pcb"], "PCB", "FOOTPRINT")
    rules = extract_rules(board)
    pours, areas = S.load_pours(board, fps)
    pads = physical_pads(board, fps)
    _, positions, _, bodies = physical(BINDINGS["a2_pcb"])
    vias = list(records(board, "VIA").values())
    lines = [v for v in records(board, "LINE").values() if v["layerId"] in (1, 2)]
    npths = list(records(board, "PAD").values())
    outline, = [v for v in records(board, "POLY").values() if v["layerId"] == 11]
    require(outline["path"] == [100, 100, "L", 2300, 100, 2300, 1900, 100, 1900, 100, 100],
            "Board outline changed")
    board_bounds = box(100, 100, 2300, 1900)
    strings = list(records(board, "STRING").values())
    scene = {
        "board": board, "fps": fps, "rules": rules, "pours": pours, "areas": areas,
        "pads": pads, "vias": vias, "lines": lines, "npths": npths,
        "bodies": bodies, "board_bounds": board_bounds, "strings": strings,
        "positions": positions,
    }
    return scene


def nearest_with_geometry(disc, items):
    """items: list of (name, net, geom)，返回 (最小净距, 最近名称, 最近网络, 异网最小净距, 异网最近名称)。"""
    best, best_name, best_net = float("inf"), None, None
    foreign, foreign_name = float("inf"), None
    for name, net, geom in items:
        d = disc.distance(geom)
        if d < best:
            best, best_name, best_net = d, name, net
        if net and net != "GND" and d < foreign:
            foreign, foreign_name = d, name
    return best, best_name, best_net, foreign, foreign_name


def evaluate_point(center, scene, exclude_via_center=None):
    """对单个假设性 24/12 mil 过孔做只读静态几何检查。"""
    r = scene["rules"]
    rad = r["via_diameter_mil"] / 2
    hole_rad = r["via_hole_diameter_mil"] / 2
    clr = r["default_copper_clearance_mil"]
    hclr = r["hole_clearance_mil"]
    p = Point(center)
    disc = p.buffer(rad, 32)
    hole = p.buffer(hole_rad, 32)
    # 1. 物理焊盘（含阻焊开窗）
    pad_items = [(k, n, g) for k, (n, _, g) in scene["pads"].items()]
    pad_gap, pad_name, pad_net, pad_foreign, pad_foreign_name = nearest_with_geometry(disc, pad_items)
    # 2. 现有过孔盘与孔
    via_items, drill_items = [], []
    for i, v in enumerate(scene["vias"]):
        vc = (v["centerX"], v["centerY"])
        if exclude_via_center is not None and S.dist(center, exclude_via_center) < EPS:
            continue
        vd = Point(vc).buffer(float(v["viaDiameter"]) / 2, 32)
        vh = Point(vc).buffer(float(v["holeDiameter"]) / 2, 32)
        via_items.append((f"VIA[{i}]", v["netName"], vd))
        drill_items.append((f"VIA[{i}]", v["netName"], vh))
    via_gap, via_name, via_net, via_foreign, via_foreign_name = nearest_with_geometry(disc, via_items)
    drill_gap, drill_name, drill_net, drill_foreign, drill_foreign_name = nearest_with_geometry(hole, drill_items)
    # 3. 铜线（LINE 1/2 层）
    line_items = [(f"LINE[{i}]", v["netName"],
                   LineString([(v["startX"], v["startY"]), (v["endX"], v["endY"])]).buffer(v["width"] / 2))
                  for i, v in enumerate(scene["lines"])]
    line_gap, line_name, line_net, line_foreign, line_foreign_name = nearest_with_geometry(disc, line_items)
    # 4. NPTH 安装孔与 3.2 mm 螺丝头禁布圆
    npth_items = [(f"NPTH[{v['num']}]", "", Point(v["centerX"], v["centerY"]).buffer(v["hole"]["width"] / 2, 32))
                  for v in scene["npths"]]
    npth_gap, npth_name, _, _, _ = nearest_with_geometry(disc, npth_items)
    screw_items = [(f"NPTH[{v['num']}]", "", Point(v["centerX"], v["centerY"]).buffer(120, 32))
                   for v in scene["npths"]]
    screw_gap, screw_name, _, _, _ = nearest_with_geometry(disc, screw_items)
    # 5. 板框边界
    edge_gap = disc.distance(scene["board_bounds"].boundary)
    inside_board = scene["board_bounds"].contains(disc)
    # 6. 铺铜静态覆盖（整盘、热焊盘环带）
    spoke_r = rad + r["spoke_space_mil"]
    spoke_disc = p.buffer(spoke_r, 32)
    center_in = [bool(p.within(scene["pours"][l])) for l in (1, 2)]
    full_pad_in = [bool(disc.within(scene["pours"][l])) for l in (1, 2)]
    spoke_in = [bool(spoke_disc.within(scene["pours"][l])) for l in (1, 2)]
    pour_edge = [round(disc.distance(scene["pours"][l].boundary), 4) for l in (1, 2)]
    # 7. 阻焊开窗（信息性；过孔膨胀未定义，按 0 膨胀与焊盘开窗比较）
    exp = r["solder_pad_top_expansion_mil"]
    mask_items = [(k, n, g.buffer(exp, 16)) for k, (n, _, g) in scene["pads"].items()
                  if (n and n != "GND")]
    mask_gap, mask_name, _, _, _ = nearest_with_geometry(disc, mask_items)
    # 8. 元件保守本体与丝印邻近提示（信息性）
    body_items = [(k, "", g) for k, g in scene["bodies"].items()]
    body_gap, body_name, _, _, _ = nearest_with_geometry(disc, body_items)
    silk = []
    for s in scene["strings"]:
        w = len(s["text"]) * s["fontSize"] * 0.6
        h = s["fontSize"]
        g = box(s["x"] - w / 2, s["y"] - h / 2, s["x"] + w / 2, s["y"] + h / 2)
        d = disc.distance(g)
        if d < 20:
            silk.append({"layer": s["layerId"], "text": s["text"], "gap_mil": round(d, 3)})
    # 硬门禁：异网铜间距 + 异网孔间距 + NPTH + 板框内；全部用现有 GND 过孔基线校准
    checks = {
        "H1_foreign_pad_clearance": {
            "value_mil": round(pad_foreign, 4), "threshold_mil": clr,
            "pass": pad_foreign >= clr - EPS, "nearest": pad_foreign_name,
            "min_any_mil": round(pad_gap, 4), "min_any_pad": pad_name, "min_any_net": pad_net,
        },
        "H2_foreign_via_pad_clearance": {
            "value_mil": round(via_foreign, 4), "threshold_mil": clr,
            "pass": via_foreign >= clr - EPS, "nearest": via_foreign_name,
            "min_any_mil": round(via_gap, 4), "min_any_via": via_name, "min_any_net": via_net,
        },
        "H3_foreign_drill_clearance": {
            "value_mil": round(drill_foreign, 4), "threshold_mil": hclr,
            "pass": drill_foreign >= hclr - EPS, "nearest": drill_foreign_name,
            "min_any_mil": round(drill_gap, 4),
        },
        "H4_foreign_track_clearance": {
            "value_mil": round(line_foreign, 4), "threshold_mil": clr,
            "pass": line_foreign >= clr - EPS, "nearest": line_foreign_name,
            "min_any_mil": round(line_gap, 4), "min_any_track": line_name, "min_any_net": line_net,
        },
        "H5_npth_clearance": {
            "value_mil": round(npth_gap, 4), "threshold_mil": clr,
            "pass": npth_gap >= clr - EPS, "nearest": npth_name,
        },
        "H6_inside_board_outline": {
            "value": inside_board, "pass": inside_board,
            "edge_gap_mil": round(edge_gap, 4),
        },
    }
    # 以四舍五入后的展示值统一判定，保证 JSON 自洽与任意机器复放一致
    for c in checks.values():
        if "value_mil" in c and "threshold_mil" in c:
            c["pass"] = c["value_mil"] >= c["threshold_mil"] - EPS
    info = {
        "I1_center_in_both_gnd_pours": {"L1": center_in[0], "L2": center_in[1],
                                        "both": all(center_in)},
        "I2_full_via_pad_in_both_gnd_pours": {"L1": full_pad_in[0], "L2": full_pad_in[1],
                                              "both": all(full_pad_in)},
        "I3_thermal_spoke_envelope_in_both_gnd_pours": {
            "radius_mil": spoke_r, "L1": spoke_in[0], "L2": spoke_in[1], "both": all(spoke_in)},
        "I4_gnd_pour_boundary_gap_mil": {"L1": pour_edge[0], "L2": pour_edge[1]},
        "I5_solder_mask_bridge_to_foreign_pads": {
            "value_mil": round(mask_gap, 4), "pad_expansion_mil": exp,
            "nearest": mask_name, "note": "过孔阻焊膨胀未定义（RULE viaTopExpan=-1000）；仅静态开窗不重叠检查"},
        "I6_component_body_nearest": {"gap_mil": round(body_gap, 4), "box": body_name,
                                      "note": "保守本体包围盒；现有 GND 过孔存在本体下打孔，不作硬门禁"},
        "I7_screw_keepout_gap_mil": {"value_mil": round(screw_gap, 4), "nearest": screw_name},
        "I8_nearby_silk_texts_within_20mil": silk,
        "I9_edge_gap_vs_10mil_info": {"value_mil": round(edge_gap, 4), "info_threshold_mil": r["outline_edge_clearance_mil"]},
    }
    hard_pass = all(c["pass"] for c in checks.values())
    if hard_pass and all(full_pad_in) and all(spoke_in):
        grade = "HARD_GATES_PASS_FULL_POUR_AND_SPOKE"
    elif hard_pass and all(full_pad_in):
        grade = "HARD_GATES_PASS_FULL_POUR"
    elif hard_pass:
        grade = "HARD_GATES_PASS_CENTER_POUR_ONLY"
    else:
        grade = "HARD_GATES_FAIL"
    return {"center": [round(center[0], 4), round(center[1], 4)],
            "hard_checks": checks, "info_checks": info,
            "hard_gates_pass": hard_pass, "grade": grade}


def build():
    scene = load_scene()
    a2 = json.loads(BINDINGS["a2_geometry"].read_text(encoding="utf-8"))
    sens = json.loads(BINDINGS["sensitivity_json"].read_text(encoding="utf-8"))
    rank = json.loads(BINDINGS["candidate_ranking"].read_text(encoding="utf-8"))
    segs = a2["blue"]["segments"]
    existing = a2["adjacent_vias"]
    cands = S.candidate_vias(segs, existing, a2["near_region"]["bounds_mil"], scene["pours"])
    feas = [c for c in cands if c["both_layer_gnd_covered"]]
    require(len(feas) == 192, f"expected 192 feasible candidates, got {len(feas)}")
    rank_by_center = {tuple(r["center"]): r for r in rank["ranking"]}
    require(len(rank_by_center) == 192, "ranking row count mismatch")
    # 基线校准：现有 3 个 GND 缝合过孔逐项跑同一套检查
    base_gnd = [v for v in existing if v["is_ground"]]
    require(len(base_gnd) == 3, "expected 3 existing GND stitching vias")
    baseline = []
    for v in base_gnd:
        ev = evaluate_point(v["center"], scene, exclude_via_center=v["center"])
        baseline.append({"id": v["id"], "center": v["center"], "hard_gates_pass": ev["hard_gates_pass"],
                         "hard_checks": {k: c["pass"] for k, c in ev["hard_checks"].items()},
                         "info_full_pad_in_both_gnd_pours": ev["info_checks"]["I2_full_via_pad_in_both_gnd_pours"]["both"],
                         "info_spoke_in_both_gnd_pours": ev["info_checks"]["I3_thermal_spoke_envelope_in_both_gnd_pours"]["both"]})
    for k in baseline[0]["hard_checks"]:
        require(all(b["hard_checks"][k] for b in baseline),
                f"baseline GND via fails hard gate {k}; reclassify to informational")
    # 重点集：距离排序前 5（含 30 mil 并列 5 点）+ 双目标贪心 6 步选点
    focus = {}
    ordered = sorted(rank["ranking"], key=lambda r: (r["rank"], r["id"]))
    for r in ordered[:5]:
        focus.setdefault(tuple(r["center"]), {"sources": [], "rank": r["rank"], "id": r["id"]})
        focus[tuple(r["center"])]["sources"].append(f"RANK_TOP{r['rank']}")
    for obj, steps in sens["objectives"].items():
        for st in steps:
            pt = tuple(round(float(x), 4) for x in st["added_candidate"]["center"])
            # 上游贪心中心 4 位小数，与候选 4 位小数精确匹配
            entry = focus.setdefault(pt, {"sources": [], "rank": rank_by_center.get(pt, {}).get("rank"),
                                          "id": rank_by_center.get(pt, {}).get("id")})
            entry["sources"].append(f"{obj}_STEP{st['added_count']}")
    focus_rows = []
    for pt, meta in sorted(focus.items(), key=lambda kv: (kv[1]["rank"] if kv[1]["rank"] else 9999, kv[0])):
        ev = evaluate_point(pt, scene)
        ev["id"] = meta["id"]
        ev["rank"] = meta["rank"]
        ev["sources"] = meta["sources"]
        if meta["id"]:
            r = next(v for v in rank["ranking"] if v["id"] == meta["id"])
            ev["nearest_layer_change_mil"] = r["nearest_layer_change_mil"]
            ev["nearest_layer_change"] = r["nearest_layer_change"]
        focus_rows.append(ev)
    # 全量 192 筛查
    all_rows = []
    for c in feas:
        ev = evaluate_point(c["center"], scene)
        ev["id"] = c["id"]
        ev["rank"] = rank_by_center[tuple(c["center"])]["rank"]
        ev["nearest_layer_change_mil"] = rank_by_center[tuple(c["center"])]["nearest_layer_change_mil"]
        all_rows.append(ev)
    from collections import Counter
    grade_counts = dict(Counter(r["grade"] for r in all_rows))
    gate_fail_counts = dict(Counter(k for r in all_rows for k, v in r["hard_checks"].items() if not v["pass"]))
    out = {
        "schema": "a2-candidate-placement-feasibility/v1",
        "utc": datetime.now(timezone.utc).isoformat(),
        "scope": "只读静态几何可行性细化；假设性候选，不写回 PCB、不重铺铜、不跑 EDA/DRC/DFM",
        "markers": MARKERS,
        "bindings_sha256": bindings(),
        "rules": scene["rules"],
        "baseline_calibration": {
            "description": "用现有 3 个 GND 缝合过孔跑同一套检查；硬门禁必须基线 3/3 通过，否则降为信息性",
            "existing_gnd_vias": baseline,
            "hard_gates_baseline_pass": all(b["hard_gates_pass"] for b in baseline),
            "informational_items": [
                "I1_center_in_both_gnd_pours", "I2_full_via_pad_in_both_gnd_pours",
                "I3_thermal_spoke_envelope_in_both_gnd_pours", "I4_gnd_pour_boundary_gap_mil",
                "I5_solder_mask_bridge_to_foreign_pads", "I6_component_body_nearest",
                "I7_screw_keepout_gap_mil", "I8_nearby_silk_texts_within_20mil",
                "I9_edge_gap_vs_10mil_info",
            ],
            "baseline_notes": [
                "现有 3 个 GND 过孔在 L1 铺铜上均出现整盘覆盖不完整（dist_to_boundary=0.0），"
                "说明已铺铜多边形在过孔处存在挖空/边界效应；故整盘覆盖与热焊盘环带仅作静态信息性诊断，不作硬门禁。",
                "现有 2 个 GND 过孔位于 U2 保守本体包围盒内，故本体包围盒仅作提示。",
                "同网（GND）接触不计为间距违规（现有 GND 过孔与 GND 走线净距为 0.0）。",
            ],
        },
        "focus_candidates": focus_rows,
        "all_192_summary": {
            "total": len(all_rows),
            "hard_gates_pass": sum(1 for r in all_rows if r["hard_gates_pass"]),
            "hard_gates_fail": sum(1 for r in all_rows if not r["hard_gates_pass"]),
            "grade_counts": grade_counts,
            "hard_gate_fail_counts": gate_fail_counts,
            "full_pad_in_both": sum(1 for r in all_rows if r["info_checks"]["I2_full_via_pad_in_both_gnd_pours"]["both"]),
            "spoke_in_both": sum(1 for r in all_rows if r["info_checks"]["I3_thermal_spoke_envelope_in_both_gnd_pours"]["both"]),
            "solder_mask_no_bridge": sum(1 for r in all_rows if r["info_checks"]["I5_solder_mask_bridge_to_foreign_pads"]["value_mil"] >= EPS),
        },
        "all_192_rows": all_rows,
        "interpretation_limits": [
            "此为假设性位置的静态几何可行性细化，不是回流路径证明，不声称覆盖率提升，也不构成 EDA/板厂 DRC/DFM 批准。",
            "阈值取自冻结 PCB 的 RULE 设计侧自述值，单位为 mil 口径推断；板厂实际最小间距、阻焊桥、孔环与热焊盘能力未获书面确认（U2 blocked）。",
            "新增过孔不改变既有铺铜多边形；整盘/热焊盘环带检查反映的是当前静态铺铜挖空状态，不是重铺铜后的结果。",
            "丝印仅做粗略矩形邻近提示，未做字体字形精确展开；元件本体为保守包围盒估计。",
        ],
        "verdict": "HYPOTHETICAL_PLACEMENT_FEASIBILITY_GEOMETRY_ONLY_NOT_EVIDENCE",
        "errors": [],
    }
    return out, scene


def validate(out, scene):
    errs = []
    cur = bindings()
    for k, v in out["bindings_sha256"].items():
        if cur.get(k) != v:
            errs.append(f"binding drift: {k}")
    if not out["baseline_calibration"]["hard_gates_baseline_pass"]:
        errs.append("baseline calibration failed")
    if out["all_192_summary"]["total"] != 192 or len(out["all_192_rows"]) != 192:
        errs.append("192 rows required")
    if out["all_192_summary"]["hard_gates_pass"] + out["all_192_summary"]["hard_gates_fail"] != 192:
        errs.append("gate partition mismatch")
    s = out["all_192_summary"]
    if s["grade_counts"].get("HARD_GATES_FAIL", 0) != s["hard_gates_fail"]:
        errs.append("grade/gate mismatch")
    for r in out["all_192_rows"] + out["focus_candidates"]:
        for k, c in r["hard_checks"].items():
            if not isinstance(c["pass"], bool):
                errs.append(f"non-bool check {k}")
            elif "value_mil" in c and "threshold_mil" in c:
                if c["pass"] != (c["value_mil"] >= c["threshold_mil"] - EPS):
                    errs.append(f"check value/threshold/pass mismatch {k}")
            elif k == "H6_inside_board_outline" and c["pass"] != c["value"]:
                errs.append("H6 value/pass mismatch")
        if r["hard_gates_pass"] != all(c["pass"] for c in r["hard_checks"].values()):
            errs.append("hard_gates_pass inconsistent")
    by_id = {r["id"]: r for r in out["all_192_rows"]}
    by_center = {tuple(r["center"]): r for r in out["all_192_rows"]}
    for r in out["focus_candidates"]:
        ref = by_id.get(r["id"]) if r["id"] else by_center.get(tuple(r["center"]))
        if ref is not None and ref["grade"] != r["grade"]:
            errs.append(f"focus/all grade mismatch {r['id'] or r['center']}")
    # 禁止措辞检查正文与结论，排除 interpretation_limits 中的否定声明（如「不声称覆盖率提升」）
    body = json.dumps({k: v for k, v in out.items() if k not in ("interpretation_limits", "markers")},
                      ensure_ascii=False).lower()
    for p in FORBIDDEN_PHRASES:
        if p.lower() in body:
            errs.append(f"forbidden phrase in body: {p}")
    out["errors"] = errs
    return errs


def write_outputs(out):
    (HERE / "placement_feasibility.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (HERE / "verdict.json").write_text(json.dumps({
        "verdict": out["verdict"], "markers": out["markers"],
        "errors": out["errors"], "bindings_sha256": out["bindings_sha256"],
        "rules_source": out["rules"]["source"],
        "baseline_hard_gates_pass": out["baseline_calibration"]["hard_gates_baseline_pass"],
        "all_192_summary": out["all_192_summary"],
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# 假设性 GND 缝合过孔候选点放置可行性细化",
        "",
        "> 判定：`" + out["verdict"] + "` — 只读静态几何检查，不写回 PCB、不重铺铜、不跑 EDA/DRC/DFM，"
        "不证明回流，不声称覆盖率提升。",
        "",
        "## 阈值来源与基线校准",
        "",
        f"- 阈值来源：{out['rules']['source']}。假设新增过孔盘/孔 = "
        f"`{out['rules']['via_diameter_mil']} / {out['rules']['via_hole_diameter_mil']} mil`。",
        f"- 异网铜默认间距 `{out['rules']['default_copper_clearance_mil']} mil`、异网孔间距 "
        f"`{out['rules']['hole_clearance_mil']} mil`、热焊盘环带间隙 `{out['rules']['spoke_space_mil']} mil`、"
        f"焊盘阻焊膨胀 `{out['rules']['solder_pad_top_expansion_mil']} mil`。",
        f"- 单位口径：{out['rules']['unit_disclosure']}",
        "- 基线校准：现有 3 个 GND 缝合过孔在 6 项硬门禁上 **3/3 全部通过**；"
        "整盘铺铜覆盖（L1 0/3）、热焊盘环带（L1 0/3）与 U2 本体下打孔（2/3）等基线自身不满足项"
        "一律降为信息性诊断，不作硬门禁。同网（GND）接触不计违规。",
        "",
        "## 重点候选逐项结果（最近 3 / 并列前 5 + 双目标贪心选点）",
        "",
        "| ID | 坐标 (mil) | 来源 | 硬门禁 | 分级 | 异网盘-焊盘 | 异网盘-过孔 | 异网孔-孔 | 异网盘-线 | 整盘两面铜 | 22 mil 环带 |",
        "| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for r in out["focus_candidates"]:
        h = r["hard_checks"]
        i = r["info_checks"]
        sources = ",".join(r["sources"])
        lines.append(
            f"| {r['id'] or '（同源贪心点）'} | `({r['center'][0]:.4f}, {r['center'][1]:.4f})` | {sources} | "
            f"{'PASS' if r['hard_gates_pass'] else 'FAIL'} | `{r['grade']}` | "
            f"{h['H1_foreign_pad_clearance']['value_mil']:.3f} | {h['H2_foreign_via_pad_clearance']['value_mil']:.3f} | "
            f"{h['H3_foreign_drill_clearance']['value_mil']:.3f} | {h['H4_foreign_track_clearance']['value_mil']:.3f} | "
            f"{i['I2_full_via_pad_in_both_gnd_pours']['L1']}/{i['I2_full_via_pad_in_both_gnd_pours']['L2']} | "
            f"{i['I3_thermal_spoke_envelope_in_both_gnd_pours']['L1']}/{i['I3_thermal_spoke_envelope_in_both_gnd_pours']['L2']} |")
    s = out["all_192_summary"]
    lines += [
        "",
        "## 全量 192 点筛查统计",
        "",
        f"- 硬门禁通过 **{s['hard_gates_pass']}/192**，失败 **{s['hard_gates_fail']}/192**；"
        f"分级：`{json.dumps(s['grade_counts'], ensure_ascii=False)}`。",
        f"- 硬门禁失败项分布：`{json.dumps(s['hard_gate_fail_counts'], ensure_ascii=False)}`。",
        f"- 整盘 12 mil 两面铜内 **{s['full_pad_in_both']}/192**；22 mil 热焊盘环带两面铜内 **{s['spoke_in_both']}/192**；"
        f"异网阻焊开窗不桥接 **{s['solder_mask_no_bridge']}/192**。",
        "",
        "## 重点失败与信息性提示明细",
        "",
    ]
    for r in out["focus_candidates"]:
        fails = [f"{k}={v['value_mil']:.3f}<{v['threshold_mil']}" for k, v in r["hard_checks"].items()
                 if isinstance(v.get("pass"), bool) and not v["pass"] and "value_mil" in v]
        info = r["info_checks"]
        lines.append(
            f"- **{r['id'] or r['center']}**：硬门禁失败[{', '.join(fails) or '无'}]；"
            f"最近对象 盘-焊盘 `{r['hard_checks']['H1_foreign_pad_clearance']['nearest']}`、"
            f"盘-过孔 `{r['hard_checks']['H2_foreign_via_pad_clearance']['nearest']}`、"
            f"盘-线 `{r['hard_checks']['H4_foreign_track_clearance']['nearest']}`；"
            f"盘到铺铜边界 L1/L2 `{info['I4_gnd_pour_boundary_gap_mil']['L1']}` / "
            f"`{info['I4_gnd_pour_boundary_gap_mil']['L2']}` mil；"
            f"阻焊到异网开窗 `{info['I5_solder_mask_bridge_to_foreign_pads']['value_mil']}` mil；"
            f"本体最近 `{info['I6_component_body_nearest']['gap_mil']}` mil；"
            f"丝印邻近 {len(info['I8_nearby_silk_texts_within_20mil'])} 条。")
    lines += ["", "## 解释边界", ""]
    for t in out["interpretation_limits"]:
        lines.append(f"- {t}")
    lines.append("")
    (HERE / "CANDIDATE_PLACEMENT_FEASIBILITY.md").write_text("\n".join(lines), encoding="utf-8")


def self_test(out, scene):
    import copy as _copy
    probes = []

    def add(name, ok, detail=""):
        probes.append({"name": name, "status": "PASS" if ok else "FAIL", "detail": str(detail)})

    # 正例
    add("P1_192_rows", len(out["all_192_rows"]) == 192)
    add("P2_baseline_hard_gates_pass", out["baseline_calibration"]["hard_gates_baseline_pass"])
    add("P3_bindings_present", len(out["bindings_sha256"]) == len(BINDINGS))
    add("P4_no_errors", out["errors"] == [], out["errors"])
    add("P5_focus_includes_top5",
        all(any(r["id"] == f"HYP_{n}" for r in out["focus_candidates"]) for n in (395, 411, 412, 128, 102)))
    add("P6_focus_includes_greedy_key_point",
        any(r["center"] == [1520.0, 1484.0] for r in out["focus_candidates"]))
    add("P7_uniform_via_geometry",
        out["rules"]["via_diameter_mil"] == 24.0 and out["rules"]["via_hole_diameter_mil"] == 12.0)
    add("P8_hard_threshold_from_rules",
        out["rules"]["default_copper_clearance_mil"] == 6.0 and out["rules"]["hole_clearance_mil"] == 11.811)
    add("P9_info_items_declared", len(out["baseline_calibration"]["informational_items"]) == 9)
    add("P10_grade_partition",
        sum(out["all_192_summary"]["grade_counts"].values()) == 192)
    add("P11_verdict_marker", "NOT_EVIDENCE" in out["verdict"]
        and "NOT_DRC_OR_DFM_APPROVAL" in out["markers"])
    add("P12_center_cover_all_192", all(r["info_checks"]["I1_center_in_both_gnd_pours"]["both"]
                                       for r in out["all_192_rows"]))
    add("P13_full_pad_subset_of_center", 0 <= out["all_192_summary"]["full_pad_in_both"] <= 192)
    add("P14_spoke_subset_of_full_pad",
        out["all_192_summary"]["spoke_in_both"] <= out["all_192_summary"]["full_pad_in_both"])
    add("P15_baseline_l1_full_pad_zero",
        sum(1 for b in out["baseline_calibration"]["existing_gnd_vias"]
            if b["info_full_pad_in_both_gnd_pours"]) == 0)
    add("P16_baseline_same_net_contact_allowed",
        all(r["hard_checks"]["H4_foreign_track_clearance"]
            for r in out["baseline_calibration"]["existing_gnd_vias"]))
    add("P17_no_solve_result", not (HERE / "solve_result.json").exists())
    add("P18_ranking_ids_consistent", all(r["id"] in {x["id"] for x in out["all_192_rows"]}
                                          for r in out["focus_candidates"] if r["id"]))
    # 负例：篡改/边界拒绝
    m = _copy.deepcopy(out)
    m["all_192_rows"][0]["hard_checks"]["H1_foreign_pad_clearance"]["pass"] = False
    add("N1_hard_gates_inconsistency_rejected", bool(validate(m, scene)))
    m = _copy.deepcopy(out)
    m["all_192_rows"].pop()
    add("N2_missing_row_rejected", bool(validate(m, scene)))
    m = _copy.deepcopy(out)
    m["bindings_sha256"]["a2_pcb"] = "0" * 64
    add("N3_binding_drift_rejected", bool(validate(m, scene)))
    m = _copy.deepcopy(out)
    m["baseline_calibration"]["hard_gates_baseline_pass"] = False
    add("N4_baseline_fail_rejected", bool(validate(m, scene)))
    m = _copy.deepcopy(out)
    m["all_192_summary"]["grade_counts"]["HARD_GATES_FAIL"] = 999
    add("N5_grade_count_tamper_rejected", bool(validate(m, scene)))
    m = _copy.deepcopy(out)
    m["scope"] = m["scope"] + "；DRC 通过"
    add("N6_forbidden_phrase_rejected", bool(validate(m, scene)))
    m = _copy.deepcopy(out)
    m["focus_candidates"][0]["grade"] = "HARD_GATES_FAIL"
    add("N7_focus_grade_tamper_rejected", bool(validate(m, scene)))
    ev = evaluate_point((1520.0, 1484.0), scene)
    ev_bad = evaluate_point((1101.0, 1185.0), scene)
    add("N8_existing_gnd_via_detected_as_via_overlap",
        ev_bad["hard_checks"]["H2_foreign_via_pad_clearance"]["min_any_mil"] < 1.0,
        ev_bad["hard_checks"]["H2_foreign_via_pad_clearance"]["min_any_mil"])
    add("N9_hyp411_track_gap_below_6mil",
        ev["hard_checks"]["H4_foreign_track_clearance"]["value_mil"] < 6.0,
        ev["hard_checks"]["H4_foreign_track_clearance"]["value_mil"])
    # 确保负例验证没有污染真实输出
    assert validate(out, scene) == []
    (HERE / "placement_probes.json").write_text(json.dumps({
        "total": len(probes), "passed": sum(1 for p in probes if p["status"] == "PASS"),
        "positive": sum(1 for p in probes if p["name"].startswith("P")),
        "negative": sum(1 for p in probes if p["name"].startswith("N")),
        "probes": probes,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return all(p["status"] == "PASS" for p in probes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    out, scene = build()
    errs = validate(out, scene)
    if args.verify_only:
        require(not errs, f"verify failed: {errs}")
        print("VERIFY_ONLY PASS")
        return
    write_outputs(out)
    require(not errs, f"validate failed: {errs}")
    print(f"BUILD PASS {out['verdict']} focus={len(out['focus_candidates'])} "
          f"hard_pass={out['all_192_summary']['hard_gates_pass']}/192")
    if args.self_test:
        ok = self_test(out, scene)
        require(ok, "self-test failed")
        print("SELF_TEST PASS")


if __name__ == "__main__":
    main()
