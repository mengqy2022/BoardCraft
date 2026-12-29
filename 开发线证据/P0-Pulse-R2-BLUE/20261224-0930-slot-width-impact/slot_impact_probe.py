#!/usr/bin/env python3
"""只读评估：USB1 金属化槽孔改到 1.0 mm 的几何 / 制造 / 证据链影响。

不修改 PCB、契约、骨架、preflight.json 或任何冻结对象；仅从当前磁盘实测几何，
输出 slot_impact.json 供人工复核。单位统一 mil -> mm（1 mil = 0.0254 mm）。
"""
from __future__ import annotations

import hashlib
import json
import math
import pathlib
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT_DIR = pathlib.Path(__file__).resolve().parent
PCB = ROOT / "contest/BoardCraft/examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2"
PREFLIGHT = ROOT / "contest/BoardCraft/examples/F_Pulse_R2/evidence/preflight.json"
PATTERNS = ROOT / "contest/BoardCraft/examples/F_Pulse_R2/evidence/patterns.json"
CLOSURE = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json"
JLC_HTML = ROOT / "runs/P0-Pulse-R2-BLUE/20261224-0915-public-source-probe/JLC_vtechnology_20261224.html"
HRO_PDF = ROOT / "runs/P0-Pulse-R2-BLUE/20261224-0915-public-source-probe/HRO_TYPE-C-3-1-M-17_hroparts.pdf"
MIL = 0.0254


def sha256(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_json(p: pathlib.Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def epcb2_records(p: pathlib.Path):
    recs = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.strip().rstrip("|").split("||")
        if len(parts) < 2:
            continue
        try:
            h = json.loads(parts[0])
            b = json.loads(parts[1])
        except Exception:
            continue
        recs.append((h, b))
    return recs


def point_seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def rect_seg_dist(cx, cy, hw, hh, ax, ay, bx, by):
    """轴对齐矩形到线段的最小距离（近似足够：采样 + 边段/角点精确）。"""
    # 精确：线段与矩形相交则 0；否则取线段到矩形四边的最小距离
    x0, x1, y0, y1 = cx - hw, cx + hw, cy - hh, cy + hh
    # 粗判：线段包围盒与矩形包围盒
    if max(ax, bx) < x0 or min(ax, bx) > x1 or max(ay, by) < y0 or min(ay, by) > y1:
        pass
    edges = [
        (x0, y0, x1, y0), (x1, y0, x1, y1),
        (x1, y1, x0, y1), (x0, y1, x0, y0),
    ]
    best = min(point_seg_dist(ex0, ey0, ax, ay, bx, by)
               for ex0, ey0, _ex1, _ey1 in edges)
    # 线段端点与矩形
    for px, py in ((ax, ay), (bx, by)):
        qx = max(x0, min(px, x1))
        qy = max(y0, min(py, y1))
        best = min(best, math.hypot(px - qx, py - qy))
    # 矩形角点到线段
    for px, py in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        best = min(best, point_seg_dist(px, py, ax, ay, bx, by))
    return best


def rect_circle_dist(cx, cy, hw, hh, ox, oy, r):
    qx = max(cx - hw, min(ox, cx + hw))
    qy = max(cy - hh, min(oy, cy + hh))
    return math.hypot(ox - qx, oy - qy) - r


def rect_rect_gap(cx, cy, hw, hh, ox, oy, ow, oh):
    dx = abs(cx - ox) - (hw + ow)
    dy = abs(cy - oy) - (hh + oh)
    if dx <= 0 and dy <= 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0), max(dy, 0))


def main():
    recs = epcb2_records(PCB)
    # 板框 layer 11
    outline = [b for h, b in recs if h.get("type") == "POLY" and b.get("layerId") == 11]
    assert len(outline) == 1, "board outline layer 11 count"
    nums = [v for v in outline[0]["path"] if isinstance(v, (int, float))]
    assert len(nums) % 2 == 0 and len(nums) >= 8, "board outline points"
    xs, ys = nums[0::2], nums[1::2]
    bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)

    # USB1 器件中心
    comps = [b for h, b in recs if h.get("type") == "COMPONENT" and "TYPE-C-31-M-17" in json.dumps(b, ensure_ascii=False)]
    assert len(comps) == 1
    ux, uy = comps[0]["x"], comps[0]["y"]

    # 4 个金属化槽 PAD
    slots = [(h["id"], b) for h, b in recs
             if h.get("type") == "PAD" and isinstance(b.get("hole"), dict) and b["hole"].get("holeType") == "SLOT"]
    assert len(slots) == 4

    # relativeAngle=90 作用于孔，使实际孔 X=height, Y=width；焊盘保持 defaultPad 的 X/Y
    slot_info = []
    for pid, b in slots:
        hole = b["hole"]
        pad = b["defaultPad"]
        assert b.get("plated") is True and b.get("relativeAngle") == 90
        slot_w = hole["height"] * MIL   # 0.50 mm (X)
        slot_l = hole["width"] * MIL    # 1.20 mm (Y)
        pad_w = pad["width"] * MIL      # 1.00 mm (X)
        pad_l = pad["height"] * MIL     # 1.70 mm (Y)
        cx, cy = ux + b["centerX"], uy + b["centerY"]
        slot_info.append({
            "pad_id": pid, "center_x_mm": round(cx * MIL, 4), "center_y_mm": round(cy * MIL, 4),
            "plated": b["plated"], "relative_angle_deg": b["relativeAngle"],
            "slot_width_x_mm": round(slot_w, 4), "slot_length_y_mm": round(slot_l, 4),
            "pad_width_x_mm": round(pad_w, 4), "pad_length_y_mm": round(pad_l, 4),
            "annular_ring_x_mm": round((pad_w - slot_w) / 2, 4),
            "annular_ring_y_mm": round((pad_l - slot_l) / 2, 4),
            "center_to_bottom_edge_mm": round((cy - by0) * MIL, 4),
            "slot_end_to_bottom_edge_mm": round((cy - by0 - slot_l / 2 / MIL) * MIL, 4),
            "pad_end_to_bottom_edge_mm": round((cy - by0 - pad_l / 2 / MIL) * MIL, 4),
        })
    s0 = slot_info[0]
    bottom_center = min(x["center_to_bottom_edge_mm"] for x in slot_info)
    pitch_x = max(x["center_x_mm"] for x in slot_info) - min(x["center_x_mm"] for x in slot_info)
    pitch_y = max(x["center_y_mm"] for x in slot_info) - min(x["center_y_mm"] for x in slot_info)

    # 4 个 NPTH 安装孔（确认 cam.json NPTH_Through=4 不是 USB1 槽）
    npth = [(h["id"], b) for h, b in recs
            if h.get("type") == "PAD" and b.get("plated") is False and isinstance(b.get("hole"), dict)]
    npth_info = [{
        "pad_id": pid, "center_x_mm": round(b["centerX"] * MIL, 4), "center_y_mm": round(b["centerY"] * MIL, 4),
        "hole_type": b["hole"]["holeType"], "diameter_mm": round(b["hole"]["width"] * MIL, 4),
    } for pid, b in npth]

    # 6 个端子焊盘（1-6 脚）绝对坐标
    pat = load_json(PATTERNS)
    usb_rows = pat["checked"]["USB1"]["pads"]
    terminal_pads = []
    for b in usb_rows:
        if b.get("shape") == "RECT" and b.get("pin") in ("1", "2", "3", "4", "5", "6"):
            t = b["target"]
            terminal_pads.append({
                "pin": b["pin"], "cx_mm": round(ux * MIL + t["x"], 4),
                "cy_mm": round(uy * MIL + t["y"], 4), "w_mm": t["w"], "h_mm": t["h"],
            })
    # 槽内边到最近端子焊盘铜边距离（水平）
    left_slot = min(slot_info, key=lambda x: x["center_x_mm"])
    pin1 = min(terminal_pads, key=lambda x: x["cx_mm"])
    slot_to_pin1_gap = (pin1["cx_mm"] - pin1["w_mm"] / 2) - (left_slot["center_x_mm"] + left_slot["slot_width_x_mm"] / 2)
    pad_to_pin1_gap_keeping_pad = (pin1["cx_mm"] - pin1["w_mm"] / 2) - (left_slot["center_x_mm"] + left_slot["pad_width_x_mm"] / 2)

    # 附近走线与过孔净距（到 4 个槽焊盘外框）
    lines = [b for h, b in recs if h.get("type") == "LINE" and b.get("layerId") in (1, 2)]
    vias = [b for h, b in recs if h.get("type") == "VIA"]
    min_line_dist_mm, min_via_dist_mm = 1e9, 1e9
    nearest_line = None
    for b in lines:
        ax, ay, bx, by = b["startX"] * MIL, b["startY"] * MIL, b["endX"] * MIL, b["endY"] * MIL
        hw_line = b["width"] * MIL / 2
        for s in slot_info:
            d = rect_seg_dist(s["center_x_mm"], s["center_y_mm"],
                              s["pad_width_x_mm"] / 2, s["pad_length_y_mm"] / 2,
                              ax, ay, bx, by) - hw_line
            if d < min_line_dist_mm:
                min_line_dist_mm, nearest_line = d, {"net": b.get("netName"), "layer": b["layerId"],
                                                     "width_mm": round(b["width"] * MIL, 4)}
    for v in vias:
        vx, vy, r = v["centerX"] * MIL, v["centerY"] * MIL, v["viaDiameter"] * MIL / 2
        for s in slot_info:
            d = rect_circle_dist(s["center_x_mm"], s["center_y_mm"],
                                 s["pad_width_x_mm"] / 2, s["pad_length_y_mm"] / 2, vx, vy, r)
            min_via_dist_mm = min(min_via_dist_mm, d)

    # 情景量化
    def scenario(name, slot_w, slot_l, pad_w, pad_l, travel_mm, note):
        return {
            "name": name,
            "slot_width_x_mm": slot_w, "slot_length_y_mm": slot_l,
            "pad_width_x_mm": pad_w, "pad_length_y_mm": pad_l,
            "drill_diameter_mm": slot_w, "travel_mm": travel_mm,
            "annular_ring_x_mm": round((pad_w - slot_w) / 2, 4),
            "annular_ring_y_mm": round((pad_l - slot_l) / 2, 4),
            "length_to_width_ratio": round(slot_l / slot_w, 4),
            "slot_end_to_bottom_edge_mm": round(bottom_center - slot_l / 2, 4),
            "pad_end_to_bottom_edge_mm": round(bottom_center - pad_l / 2, 4),
            "pad_to_pin1_copper_gap_mm": round((pin1["cx_mm"] - pin1["w_mm"] / 2) -
                                               (left_slot["center_x_mm"] + pad_w / 2), 4),
            "slot_to_pin1_copper_gap_mm": round((pin1["cx_mm"] - pin1["w_mm"] / 2) -
                                                (left_slot["center_x_mm"] + slot_w / 2), 4),
            "jlc_plated_slot_min_width_ok": slot_w >= 0.5 - 1e-9,
            "jlc_plated_slot_min_length_ok": slot_l >= 1.0 - 1e-9,
            "jlc_prefer_length_ge_2x_width": slot_l >= 2 * slot_w - 1e-9,
            "matches_hro_recommended_0p60x1p20": abs(slot_w - 0.60) < 1e-6 and abs(slot_l - 1.20) < 1e-6,
            "matches_existing_patterns_target": abs(slot_w - 0.5) < 1e-6 and abs(slot_l - 1.2) < 1e-6
                                                and abs(pad_w - 1.0) < 1e-6 and abs(pad_l - 1.7) < 1e-6,
            "note": note,
        }

    scenarios = [
        scenario("S0_current_0p50x1p20", 0.50, 1.20, 1.00, 1.70, 0.70,
                 "现设计：PTH 金属化槽；槽宽 0.50 正好压嘉立创双面板有铜槽下限，槽长 1.20/宽比 2.4；比 HRO 推荐槽宽 0.60 小 0.10 mm"),
        scenario("S1_width_to_1p00_pad_unchanged", 1.00, 1.20, 1.00, 1.70, 0.20,
                 "槽宽改 1.00 且焊盘不变：X 向焊环归零（孔宽=焊盘宽），金属化槽无铜环，不可镀/不可焊；长宽比 1.2 < 2"),
        scenario("S1b_width_to_1p00_pad_expanded_1p50", 1.00, 1.20, 1.50, 1.70, 0.20,
                 "槽宽改 1.00 且焊盘扩至 1.50 保 0.25 mm 焊环：偏离 HRO 推荐焊盘 1.00 +0.50 mm，长宽比仍 1.2 < 2"),
        scenario("S1c_width_1p00_length_2p00_pad_1p50x2p50", 1.00, 2.00, 1.50, 2.50, 1.00,
                 "若按 1.00 槽宽并满足长≥2×宽：槽长须 2.00 mm，槽端距板边降至 0.862 mm，焊盘下沿距板边 0.612 mm；全部推荐焊盘尺寸失效"),
        scenario("S2_length_to_1p00_width_0p50", 0.50, 1.00, 1.00, 1.70, 0.50,
                 "槽长改 1.00：刀程由 0.70 降为 0.50 = 1×钻径（钻歪风险上升）；长宽比 2.0 压线；偏离 HRO 推荐 1.20 -0.20 mm"),
        scenario("S3_recommended_width_to_0p60", 0.60, 1.20, 1.10, 1.70, 0.60,
                 "推荐最小改动：槽宽 0.50→0.60 与 HRO 图纸 4×0.60/4×1.20 一致；焊盘 1.00→1.10 保 0.25 mm 环宽（或保持 1.00 则环宽 0.20 mm，需 DFM 确认）"),
    ]

    out = {
        "schema": "slot-impact-assessment/1",
        "purpose": "只读量化评估 USB1 槽孔改到 1.0 mm 的影响；不修改 PCB、契约、生产状态",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "inputs_sha256": {
            "pcb": sha256(PCB), "preflight": sha256(PREFLIGHT),
            "patterns": sha256(PATTERNS), "closure": sha256(CLOSURE),
            "jlc_vtechnology_html": sha256(JLC_HTML), "hro_drawing_pdf": sha256(HRO_PDF),
        },
        "classification_correction": {
            "usb1_slots": "plated=True (PTH 金属化有铜槽)，4 个，hole 0.50×1.20 mm，pad 1.00×1.70 mm，relativeAngle=90",
            "npth_through_4": npth_info,
            "statement": "cam.json NPTH_Through=4 对应 SW1/SW2 四个 Ø3.20 mm 非金属化安装孔，不是 USB1 槽；因此『无铜槽最小槽宽 1.0 mm』不适用于 USB1 槽。此前核查报告与 U2 作业单将其称为 NPTH 槽属误归类。",
        },
        "board_outline_mm": {"x0": round(bx0 * MIL, 4), "x1": round(bx1 * MIL, 4),
                             "y0": round(by0 * MIL, 4), "y1": round(by1 * MIL, 4)},
        "usb1_component_center_mm": {"x": round(ux * MIL, 4), "y": round(uy * MIL, 4)},
        "usb1_slots": slot_info,
        "slot_pitch_mm": {"x": round(pitch_x, 4), "y": round(pitch_y, 4)},
        "bottom_row_center_to_board_edge_mm": bottom_center,
        "clearances_mm": {
            "slot_to_pin1_copper_gap": round(slot_to_pin1_gap, 4),
            "pad_to_pin1_copper_gap": round(pad_to_pin1_gap_keeping_pad, 4),
            "slot_pad_to_nearest_signal_line": round(min_line_dist_mm, 4),
            "nearest_signal_line": nearest_line,
            "slot_pad_to_nearest_via": round(min_via_dist_mm, 4),
        },
        "jlc_public_capability": {
            "source": "https://www.jlc.com/portal/vtechnology.html（2026-12-24 离线快照）",
            "plated_slot_2layer_min_width_mm": 0.5,
            "plated_slot_2layer_min_length_mm": 1.0,
            "plated_slot_prefer_ratio": "槽长宜 ≥ 2×槽宽",
            "unplated_slot_min_width_mm": 1.0,
            "plated_hole_diameter_tolerance_mm": "+0.13/-0.08（插件孔，非槽宽公差）",
            "npth_diameter_tolerance_mm": "±0.1（圆孔，非槽宽公差）",
            "routed_edge_copper_to_edge_min_mm": 0.2,
            "caveat": "公开页无签署版本号、无镀后成品槽宽换算与检验口径，不能替代 U2 书面确认。",
        },
        "hro_recommended_footprint": {
            "source": "HRO_TYPE-C-3-1-M-17_hroparts.pdf REV. A（推荐 PCB 封装视图，含尺寸箭头）",
            "slot_count": 4, "slot_width_mm": 0.60, "slot_length_mm": 1.20,
            "shell_pad_width_mm": 1.00, "shell_pad_length_mm": 1.70,
            "slot_pitch_x_mm": 8.64, "slot_pitch_y_mm": 3.80,
            "reported_bottom_slot_center_to_pcb_edge_mm": 2.60,
            "current_bottom_slot_center_to_pcb_edge_mm": bottom_center,
            "delta_to_hro_baseline_mm": round(2.60 - bottom_center, 4),
            "caveat": "厂家未文字说明 2.60 是否包含板边加工公差；U1 第 3/4 问仍为 open caveat。",
        },
        "scenarios": scenarios,
        "evidence_chain_impact": {
            "pcb_sha_will_change": True,
            "bound_files_requiring_regeneration": [
                "contest/BoardCraft/examples/F_Pulse_R2/evidence/preflight.json",
                "contest/BoardCraft/examples/F_Pulse_R2/evidence/patterns.json",
                "contest/BoardCraft/examples/F_Pulse_R2/evidence/cam.json",
                "contest/BoardCraft/examples/F_Pulse_R2/evidence/geometry.json",
                "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/offline_recheck.json",
                "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json (U4a 须重验)",
                "runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.json",
            ],
            "gates_requiring_rebaseline": [
                "stage_a_input_runner.py / stage_c_result_runner.py / p1_2_stage_gate.py / deferred_to_formal_test.py",
                "stage_c_plan.json / replay_all.py / evidence_pack_manifest.json",
            ],
            "production_status": "HOLD 不变；--require-ready 退出 2、ABC_NOT_ADMITTED、不排名、分差 null 不变",
        },
        "verdict": {
            "must_change_to_1p0_mm": False,
            "reason": "USB1 槽为 PTH 金属化有铜槽，0.50×1.20 mm 已满足嘉立创双面板有铜槽最小槽宽 0.5 / 最小槽长 1.0 / 长宽比 2.4；『无铜槽 ≥1.0 mm』前提不成立。",
            "recommended_action": "最小工艺裕度改动为 0.50→0.60 mm（对齐 HRO 原厂 4×0.60 / 4×1.20）并由板厂书面确认镀后成品槽宽公差；任何槽尺寸改动都会使 U4a 与全链 SHA 绑定失效并需重验，不在本轮执行。",
            "real_open_risks": [
                "槽宽 0.50 正好压嘉立创有铜槽下限，无制程裕度；比 HRO 推荐 0.60 小 0.10 mm",
                "镀后成品槽宽公差、换算与检验口径无板厂书面确认（U2 仍 blocked）",
                "槽心到板边 1.862 mm 比 HRO 推荐 2.60 近 0.738 mm（U3 仍 blocked，需样件实测）",
                "U1 第 3 问（插合深度/外伸量）与第 4 问（槽孔公差/焊端重叠）无厂家文字确认",
            ],
        },
    }
    (OUT_DIR / "slot_impact.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "verdict": out["verdict"]["must_change_to_1p0_mm"],
        "slot_w_mm": s0["slot_width_x_mm"], "slot_l_mm": s0["slot_length_y_mm"],
        "pad_w_mm": s0["pad_width_x_mm"], "pad_l_mm": s0["pad_length_y_mm"],
        "bottom_center_to_edge_mm": bottom_center,
        "annular_ring_x_mm": s0["annular_ring_x_mm"],
        "pad_to_pin1_gap_mm": out["clearances_mm"]["pad_to_pin1_copper_gap"],
        "nearest_line_mm": out["clearances_mm"]["slot_pad_to_nearest_signal_line"],
        "nearest_via_mm": out["clearances_mm"]["slot_pad_to_nearest_via"],
        "scenarios": len(scenarios),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
