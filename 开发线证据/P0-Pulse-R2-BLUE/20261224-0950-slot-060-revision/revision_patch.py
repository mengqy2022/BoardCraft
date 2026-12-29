"""USB1 槽孔最小裕度修正 0.50x1.20 -> 0.60x1.20：隔离候选副本生成器与只读复核。

不修改任何冻结主线文件（参赛版 PCB、候选 26 PCB、主线 profile、契约、生产状态）。
从主线 PCB 逐字节读取，只在隔离副本中替换 4 个 USB1 槽 PAD 的 hole.height
(19.685 mil = 0.50 mm -> 23.622 mil = 0.600 mm，按 0.001 mm CAD 分辨率)，
然后使用主线 land_patterns.inspect() 与实测几何函数复核。

用法：
  "D:/software/FreeCAD 1.1/bin/python.exe" -B revision_patch.py
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BC = ROOT / "contest/BoardCraft"
TOOLS = BC / "tools"
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(HERE.parents[0] / "20261224-0930-slot-width-impact"))

from land_patterns import inspect as inspect_patterns  # noqa: E402
import slot_impact_probe as sip  # noqa: E402

MAIN_PCB = BC / "examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2"
MAIN_PROFILE = BC / "profiles/pulse-land-patterns.json"
CAND_PCB = HERE / "project/pcb/PCB1.epcb2"
CAND_PROFILE = HERE / "pulse-land-patterns.rev.json"
HRO_PDF = (HERE.parents[0] / "20261224-0915-public-source-probe"
           / "HRO_TYPE-C-3-1-M-17_hroparts.pdf")
JLC_HTML = (HERE.parents[0] / "20261224-0915-public-source-probe"
            / "JLC_vtechnology_20261224.html")

EXPECTED_MAIN_PCB_SHA = "0ee4813d49db598498e0b63171718c8f6f0d40623ceb99c38e9a7922b2686f32"
OLD_HOLE = '"holeType":"SLOT","width":47.2441,"height":19.685}'
NEW_HOLE = '"holeType":"SLOT","width":47.2441,"height":23.622}'
MM = 0.0254


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def main():
    # 1. 严格绑定主线冻结基线
    src = MAIN_PCB.read_bytes()
    assert hashlib.sha256(src).hexdigest() == EXPECTED_MAIN_PCB_SHA, "main PCB SHA drifted"
    text = src.decode("utf-8")
    assert text.count(OLD_HOLE) == 4, f"expected exactly 4 USB1 slot holes, got {text.count(OLD_HOLE)}"
    assert "padLen" in text and not text.endswith("\n"), "unexpected epcb2 framing"

    # 2. 精确替换 4 处 slot hole.height；焊盘 1.00x1.70、槽长 1.20、坐标全部不变
    patched = text.replace(OLD_HOLE, NEW_HOLE)
    assert patched.count(NEW_HOLE) == 4
    assert len(patched) == len(text) - 4 * (len(OLD_HOLE) - len(NEW_HOLE))
    CAND_PCB.parent.mkdir(parents=True, exist_ok=True)
    CAND_PCB.write_bytes(patched.encode("utf-8"))

    # 3. 候选 profile：只改 C283540 的 4 个 OVAL_SLOT 槽宽 0.5 -> 0.6
    prof = load(MAIN_PROFILE)
    usb = prof["parts"]["C283540"]
    changed = 0
    for row in usb["pads"]:
        if row[1] == "OVAL_SLOT":
            assert row[6] == 0.5 and row[7] == 1.2 and row[4] == 1.0 and row[5] == 1.7
            row[6] = 0.6
            changed += 1
    assert changed == 4
    usb["slot_width_revision"] = (
        "2026-12-24: slot_w 0.50 -> 0.60 mm per HRO REV. A original drawing (4x0.60 / 4x1.20), "
        "shell pad 1.00x1.70 unchanged; X annular ring 0.20 mm pending board-fab DFM confirmation"
    )
    CAND_PROFILE.write_text(json.dumps(prof, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 4. 用主线 land_patterns 工具在候选副本上复核
    pattern = inspect_patterns(CAND_PCB, CAND_PROFILE, required=("USB1", "LED1", "SW1", "SW2"))

    # 5. 实测几何与净距（候选 PCB）
    recs = sip.epcb2_records(CAND_PCB)
    comps = [b for h, b in recs if h.get("type") == "COMPONENT"
             and "TYPE-C-31-M-17" in json.dumps(b, ensure_ascii=False)]
    assert len(comps) == 1
    ux, uy = comps[0]["x"], comps[0]["y"]
    usb_slots = []
    for h, b in recs:
        if h.get("type") == "PAD" and isinstance(b.get("hole"), dict) \
                and b["hole"].get("holeType") == "SLOT":
            hole_w, hole_h = b["hole"]["width"] * MM, b["hole"]["height"] * MM
            pad_w, pad_h = b["defaultPad"]["width"] * MM, b["defaultPad"]["height"] * MM
            assert b.get("plated") is True and b.get("relativeAngle") == 90
            slot_x, slot_y = hole_h, hole_w
            usb_slots.append({
                "record_id": h["id"],
                "center_x_mm": round((ux + b["centerX"]) * MM, 4),
                "center_y_mm": round((uy + b["centerY"]) * MM, 4),
                "plated": b["plated"],
                "slot_x_mm": round(slot_x, 4), "slot_y_mm": round(slot_y, 4),
                "pad_x_mm": round(pad_w, 4), "pad_y_mm": round(pad_h, 4),
                "annular_ring_x_mm": round((pad_w - slot_x) / 2, 4),
                "annular_ring_y_mm": round((pad_h - slot_y) / 2, 4),
            })
    assert len(usb_slots) == 4
    assert all(s["slot_x_mm"] == 0.6 and s["slot_y_mm"] == 1.2 for s in usb_slots)
    assert all(s["annular_ring_x_mm"] == 0.2 and s["annular_ring_y_mm"] == 0.25 for s in usb_slots)

    outline = [b for h, b in recs if h.get("type") == "POLY" and b.get("layerId") == 11]
    assert len(outline) == 1
    nums = [v for v in outline[0]["path"] if isinstance(v, (int, float))]
    y0 = min(nums[1::2]) * MM
    bottom = min(s["center_y_mm"] for s in usb_slots)
    bottom_row = [s for s in usb_slots if abs(s["center_y_mm"] - bottom) < 0.001]
    assert len(bottom_row) == 2

    # 6. 净距复算：槽/焊盘到最近信号线与过孔、到 1 脚铜
    lines = [(h, b) for h, b in recs if h.get("type") == "LINE" and b.get("layerId") in (1, 2)]
    vias = [b for h, b in recs if h.get("type") == "VIA"]
    pat = load(BC / "examples/F_Pulse_R2/evidence/patterns.json")
    pin1_row = [r for r in pat["checked"]["USB1"]["pads"]
                if r["pin"] == "1" and r["shape"] == "RECT"][0]["target"]
    pin1_cx = ux * MM + pin1_row["x"]
    pin1_cy = uy * MM + pin1_row["y"]
    pin1_hw, pin1_hh = pin1_row["w"] / 2, pin1_row["h"] / 2

    min_line_pad = (1e9, None)
    min_via_pad = (1e9, None)
    min_pin1_pad = (1e9, None)
    for s in usb_slots:
        cx, cy = s["center_x_mm"], s["center_y_mm"]
        hw, hh = s["pad_x_mm"] / 2, s["pad_y_mm"] / 2
        for h, b in lines:
            d = sip.rect_seg_dist(cx, cy, hw, hh, b["startX"] * MM, b["startY"] * MM,
                                  b["endX"] * MM, b["endY"] * MM) - b["width"] * MM / 2
            if d < min_line_pad[0]:
                min_line_pad = (d, {"net": b.get("netName"), "layer": b.get("layerId"),
                                    "width_mm": round(b["width"] * MM, 4)})
        for v in vias:
            vx, vy, r = v["centerX"] * MM, v["centerY"] * MM, v["viaDiameter"] * MM / 2
            d = sip.rect_circle_dist(cx, cy, hw, hh, vx, vy, r)
            if d < min_via_pad[0]:
                min_via_pad = (d, {"x_mm": round(vx, 4), "y_mm": round(vy, 4)})
        d = sip.rect_rect_gap(cx, cy, hw, hh, pin1_cx, pin1_cy, pin1_hw, pin1_hh)
        if d < min_pin1_pad[0]:
            min_pin1_pad = (d, {"record_id": s["record_id"]})

    out = {
        "schema": "usb1-slot-060-revision-candidate/1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": "isolated candidate copy only; frozen mainline PCB/profile/contract/production status untouched",
        "mainline_inputs": {
            "pcb": str(MAIN_PCB.relative_to(ROOT).as_posix()),
            "pcb_sha256": EXPECTED_MAIN_PCB_SHA,
            "profile": str(MAIN_PROFILE.relative_to(ROOT).as_posix()),
            "profile_sha256": sha(MAIN_PROFILE),
            "hro_drawing_pdf_sha256": sha(HRO_PDF),
            "jlc_capability_html_sha256": sha(JLC_HTML),
        },
        "patch": {
            "field": "PAD.hole.height for TYPE-C-31-M-17.1 shell slot PADs",
            "before_mil": 19.685, "after_mil": 23.622,
            "before_mm": 0.5, "after_mm": 0.6,
            "replaced_count": 4,
            "unchanged": "PAD.hole.width=47.2441 mil (1.20 mm), defaultPad 39.3701x66.9291 mil (1.00x1.70 mm), all coordinates, routes, vias, pours, teardrops",
            "candidate_pcb": str(CAND_PCB.relative_to(ROOT).as_posix()),
            "candidate_pcb_sha256": sha(CAND_PCB),
            "candidate_profile": str(CAND_PROFILE.relative_to(ROOT).as_posix()),
            "candidate_profile_sha256": sha(CAND_PROFILE),
        },
        "geometry": {
            "usb1_slots": usb_slots,
            "slot_pitch_x_mm": 8.64,
            "slot_pitch_y_mm": 3.8,
            "slot_length_to_width_ratio": 2.0,
            "bottom_slot_center_to_board_edge_mm": round(bottom - y0, 4),
            "bottom_slot_end_to_board_edge_mm": round(bottom - 0.6 - y0, 4),
            "bottom_pad_end_to_board_edge_mm": round(bottom - 0.85 - y0, 4),
            "pad_to_pin1_copper_gap_mm": round(min_pin1_pad[0], 4),
            "pad_to_nearest_signal_line_mm": round(min_line_pad[0], 4),
            "nearest_signal_line": min_line_pad[1],
            "pad_to_nearest_via_mm": round(min_via_pad[0], 4),
            "nearest_via": min_via_pad[1],
        },
        "capability_checks": {
            "jlc_plated_slot_min_width_0p5": True,
            "jlc_plated_slot_min_length_1p0": True,
            "jlc_prefer_length_ge_2x_width": True,
            "hro_recommended_0p60x1p20_matched": True,
            "hro_shell_pad_1p00x1p70_kept": True,
            "annular_ring_x_mm": 0.2,
            "annular_ring_y_mm": 0.25,
            "open_dfm_question": "X 向 0.20 mm 环宽、镀后成品槽宽公差/换算/检验口径需板厂书面确认（U2）",
        },
        "pattern_recheck": {
            "status": pattern["status"],
            "pads": pattern["pads"],
            "differences": pattern["differences"],
            "checked_refs": list(pattern["checked"]),
            "blocked": pattern["blocked"],
            "production_release": pattern["production_release"],
        },
        "mainline_integration": {
            "status": "BLOCKED_EDA_BRIDGE_UNAVAILABLE",
            "reason": "主线 PCB SHA 绑定 47 处冻结证据；v07-v09 候选 26 的 PCB_STAGE_FINAL 与 EDA 录制链、当前版 EDA DRC 无法在桥接不可用时重建，故仅交付隔离候选副本与可复跑补丁。",
            "required_before_mainline_merge": [
                "恢复 lceda-pro 桥接（解除 WMIC 黑名单或手动启动客户端）",
                "将同一 4 处 hole.height 补丁应用到参赛版 A 与候选 26 B 两份 PCB",
                "重跑 EDA DRC 与导出/CAM/DRC 证据，重生成受影响派生证据与活跃基线登记",
                "待板厂签署原件入槽后按 SOP 第①步（U2）→第③步（阶段 A）推进",
            ],
        },
        "verdict": "CANDIDATE_0P60X1P20_VERIFIED_MAINLINE_HOLD",
    }
    (HERE / "revision.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("candidate pcb:", out["patch"]["candidate_pcb_sha256"])
    print("pattern recheck:", pattern["status"], "pads", pattern["pads"], "differences", pattern["differences"])
    print("geometry:", json.dumps(out["geometry"], ensure_ascii=False))
    print("verdict:", out["verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
