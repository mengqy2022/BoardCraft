"""P1-2 阶段 A 可合法执行部分：BLUE 近端区域几何细化 + 激励/边界来源登记。

只读当前候选 26 的 PCB 与既有证据，重算近端区域几何并绑定 pcb_sha256。
不做场求解、不填无依据数值、不冒充 A1 板厂能力版本、不改变任何结论或生产状态。
"""
import argparse
import copy
import hashlib
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TOOLS = ROOT / "contest/BoardCraft/tools"
sys.path.insert(0, str(TOOLS))

from contest_pins import native, records, attrs  # noqa: E402
from pulse_geometry import MM, physical_pads, add_ground_pours  # noqa: E402
from shapely import LineString, Point, union_all  # noqa: E402

S = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09"
PCB = S / "pcb/PCB1.epcb2"
INPUTS = {
    "pcb": PCB,
    "stage": S / "PCB_STAGE_FINAL.json",
    "copper": S / "evidence/copper.json",
    "geometry": S / "evidence/geometry.json",
    "review": S / "evidence/engineering-review.json",
    "baseline": ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2350-p1-2-plan/blue_return_baseline.json",
}
NEAR_RADIUS_MIL = 200.0


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def blue_geometry(board):
    """中心线与过孔几何用原生 mil；线宽/孔径一并保留，便于边缘间距复算。"""
    lines = records(board, "LINE")
    vias = records(board, "VIA")
    pads = records(board, "PAD_NET")
    segs = []
    for ident, v in lines.items():
        if v["netName"] != "BLUE":
            continue
        g = LineString([(v["startX"], v["startY"]), (v["endX"], v["endY"])])
        segs.append({"id": ident, "layerId": v["layerId"], "width_mil": v["width"],
                     "start": [v["startX"], v["startY"]], "end": [v["endX"], v["endY"]],
                     "length_mil": round(g.length, 6), "length_mm": round(g.length * MM, 6),
                     "geom": g})
    bv = []
    for ident, v in vias.items():
        if v["netName"] != "BLUE":
            continue
        bv.append({"id": ident, "center": [v["centerX"], v["centerY"]],
                   "holeDiameter_mil": v["holeDiameter"], "viaDiameter_mil": v["viaDiameter"],
                   "geom": Point(v["centerX"], v["centerY"]).buffer(v["viaDiameter"] / 2, 32)})
    bp = [{"pad_net_key": k, "padNet": v["padNet"]} for k, v in pads.items() if v["padNet"] == "BLUE"]
    return segs, bv, bp


def near_region(segs, bv, radius):
    xs, ys = [], []
    for s in segs:
        xs += [s["start"][0], s["end"][0]]
        ys += [s["start"][1], s["end"][1]]
    for v in bv:
        xs.append(v["center"][0]); ys.append(v["center"][1])
    return {"definition": "BLUE 走线 + 过孔包围盒按明示半径扩张（mil），仅作局部细化窗口",
            "radius_mil": radius,
            "bounds_mil": [round(min(xs) - radius, 3), round(min(ys) - radius, 3),
                           round(max(xs) + radius, 3), round(max(ys) + radius, 3)]}


def adjacent_vias(board, blue_union, radius):
    out = []
    for ident, v in records(board, "VIA").items():
        p = Point(v["centerX"], v["centerY"])
        d = p.distance(blue_union)
        if d > radius:
            continue
        out.append({"id": ident, "netName": v["netName"], "center": [v["centerX"], v["centerY"]],
                    "holeDiameter_mil": v["holeDiameter"], "viaDiameter_mil": v["viaDiameter"],
                    "distance_to_blue_copper_mil": round(d, 4),
                    "distance_to_blue_copper_mm": round(d * MM, 6),
                    "is_blue": v["netName"] == "BLUE",
                    "is_ground": v["netName"] == "GND",
                    # 基线已证明 loops_mentioning_blue 为空：邻近 GND 过孔只是候选参考，不能称专用回流过孔
                    "proven_return_for_blue": False})
    out.sort(key=lambda x: x["distance_to_blue_copper_mil"])
    return out


def neighbor_clearance(board, segs, region):
    """同层异网走线的中心线距与边缘距；不同层不构成间距约束，单独计数不计入最小值。"""
    x0, y0, x1, y1 = region["bounds_mil"]
    rows, cross_layer = [], 0
    for ident, v in records(board, "LINE").items():
        if v["netName"] == "BLUE":
            continue
        g = LineString([(v["startX"], v["startY"]), (v["endX"], v["endY"])])
        if g.bounds[2] < x0 or g.bounds[0] > x1 or g.bounds[3] < y0 or g.bounds[1] > y1:
            continue
        for s in segs:
            if s["layerId"] != v["layerId"]:
                cross_layer += 1
                continue
            center = g.distance(s["geom"])
            edge = center - (v["width"] + s["width_mil"]) / 2
            rows.append({"line_id": ident, "netName": v["netName"], "layerId": v["layerId"],
                         "width_mil": v["width"], "blue_segment": s["id"],
                         "centerline_distance_mil": round(center, 4),
                         "edge_to_edge_mil": round(edge, 4),
                         "edge_to_edge_mm": round(edge * MM, 6)})
    rows.sort(key=lambda x: x["edge_to_edge_mil"])
    return {"scope": "仅同层异网 LINE 对 BLUE LINE；中心线距与边缘距分别列出，不含焊盘与过孔",
            "cross_layer_pairs_excluded": cross_layer,
            "comparisons": len(rows),
            "minimum_edge_to_edge_mil": rows[0]["edge_to_edge_mil"] if rows else None,
            "nearest": rows[:10]}


def reference_plane_gaps(board, footprints, segs):
    """对面层 GND 铺铜对 BLUE 线段的覆盖比例；缺口长度即未被参考铜覆盖的中心线长度。"""
    objects = dict(physical_pads(board, footprints))
    layers = add_ground_pours(board, objects)
    fills = {}
    for key, (net, layer, geom) in objects.items():
        if key.startswith("fill:"):
            fills.setdefault(int(layer), []).append(geom)
    union = {k: union_all(v) for k, v in fills.items()}
    rows = []
    for s in segs:
        ref = 3 - s["layerId"]  # 两层板：参考层为另一铜层
        covered = s["geom"].intersection(union[ref]).length if ref in union else 0.0
        rows.append({"blue_segment": s["id"], "signal_layer": s["layerId"], "reference_layer": ref,
                     "segment_length_mil": s["length_mil"],
                     "covered_length_mil": round(covered, 4),
                     "gap_length_mil": round(s["length_mil"] - covered, 4),
                     "gap_length_mm": round((s["length_mil"] - covered) * MM, 6),
                     "covered_ratio": round(covered / s["length_mil"], 6)})
    return {"scope": "POUR/POURED 解析出的 GND 铺铜轮廓，对面层覆盖；非场求解、非平面完整性结论",
            "gnd_area_mm2": layers,
            "total_gap_length_mil": round(sum(r["gap_length_mil"] for r in rows), 4),
            "total_gap_length_mm": round(sum(r["gap_length_mm"] for r in rows), 6),
            "segments": rows}


def a3_registration(stage):
    """激励/边界条件只登记来源与缺口，无依据的数值一律不填。"""
    clue = None
    for c in stage.get("checks", []) if isinstance(stage.get("checks"), list) else []:
        if "BLUE" in str(c.get("rationale", "")) and "MHz" in str(c.get("rationale", "")):
            clue = c.get("rationale")
    if clue is None:
        text = json.dumps(stage, ensure_ascii=False)
        marker = "无阻抗控制组，按 SWD ≤1 MHz / I²C 100 kHz 条件评估边沿与负载；实测与仿真未做。"
        clue = marker if marker in text else None
    items = [
        {"id": "A3-1", "item": "BLUE 激励波形 / 频率范围 / 上升沿", "status": "missing_sourced_value",
         "value": None, "source": None, "required_from": "设计侧给出并标注来源",
         "note": "现有证据只有整板评估条件，不能作为 BLUE 专用激励定义"},
        {"id": "A3-2", "item": "端口定义（源端/负载端、参考地）", "status": "missing_sourced_value",
         "value": None, "source": None, "required_from": "设计侧 + 原理图/BOM 依据", "note": ""},
        {"id": "A3-3", "item": "边界条件与求解域", "status": "missing_sourced_value",
         "value": None, "source": None, "required_from": "求解责任人", "note": ""},
        {"id": "A3-4", "item": "求解器名称/版本、网格与收敛判据", "status": "not_executed",
         "value": None, "source": None, "required_from": "阶段 B", "note": "本轮不执行场求解"},
    ]
    return {"policy": "无依据的数值不填；只登记可引用线索与缺口，不得由设计侧复算冒充",
            "only_related_clue": {"path": "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/PCB_STAGE_FINAL.json",
                                  "text": clue,
                                  "usable_as_blue_excitation": False,
                                  "why": "整板 SI 评估条件，非 BLUE 端口激励/频率范围定义，且明示实测与仿真未做"},
            "items": items, "filled_values": 0}


def build(ev, board, footprints, pcb_sha, radius=NEAR_RADIUS_MIL):
    stage, copper, geometry, baseline = ev["stage"], ev["copper"], ev["geometry"], ev["baseline"]
    errs = []
    expected = baseline["pcb_sha256"]
    if not (pcb_sha == expected == stage["artifacts"]["pcb"]["sha256"]
            == copper["pcb_sha256"] == geometry["pcb_sha256"]):
        errs.append("pcb_sha256 mismatch across pcb/stage/copper/geometry/baseline")
    segs, bv, bp = blue_geometry(board)
    total_mil = sum(s["length_mil"] for s in segs)
    total_mm = total_mil * MM
    published_rounded = copper["track_length_mm"].get("BLUE")
    published_exact = baseline["anchors"]["blue_candidate_exact_mm"]
    if abs(round(total_mm, 3) - published_rounded) > 1e-6:
        errs.append("BLUE length disagrees with published copper.json rounded value")
    if abs(total_mm - published_exact) > 0.00001:
        errs.append("BLUE length disagrees with selected_c26 exact value")
    blue_union = union_all([s["geom"] for s in segs] + [v["geom"] for v in bv])
    region = near_region(segs, bv, radius)
    out = {
        "schema": "p1-2-stage-a-geometry-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "inputs_sha256": {k: sha(INPUTS[k]) for k in INPUTS},
        "pcb_sha256": pcb_sha,
        "pcb_sha_consistent": not errs,
        "near_region": region,
        "blue": {
            "segment_count": len(segs), "via_count": len(bv), "pad_net_count": len(bp),
            "total_length_mil": round(total_mil, 6), "total_length_mm": round(total_mm, 6),
            "published_rounded_mm": published_rounded, "published_exact_mm": published_exact,
            "segments": [{k: v for k, v in s.items() if k != "geom"} for s in segs],
            "vias": [{k: v for k, v in x.items() if k != "geom"} for x in bv],
            "pad_nets": bp,
        },
        "adjacent_vias": adjacent_vias(board, blue_union, radius),
        "neighbor_net_clearance": neighbor_clearance(board, segs, region),
        "reference_plane_gaps": reference_plane_gaps(board, footprints, segs),
        "a1_stackup_materials": {
            "status": "BLOCKED_EXTERNAL_INPUT",
            "required": "板厂能力版本：层叠、Dk/Df、铜厚、阻焊与公差",
            "acceptance": "责任方原件 + attestation（与 preflight 输入 ② 共用能力版本），写入共同制造条件清单",
            "reason": "设计侧复算或资料页不得冒充；契约禁止捷径",
        },
        "a3_excitation_and_boundaries": a3_registration(stage),
        "stage_a_status": "PARTIAL_A2_A3_REGISTERED_ONLY",
        "boundaries": [
            "纯离线几何重算与来源登记，不跑 EDA、不做场求解、不测样机、不证明仿真/合规。",
            "几何改动需重跑本脚本生成新基线；不得改写候选 26 正式字节。",
            "A1 需责任方原件；A3 不填无依据数值；阶段 B/C 未执行，P1-2 未关闭。",
            "不改变 V09 六类结论、契约状态、生产 HOLD；不排名、不计算分差、不进入 P1-3。",
        ],
        "errors": errs,
    }
    return out


def self_test():
    ev = {k: load(p) for k, p in INPUTS.items() if k != "pcb"}
    _, board, fps = native(PCB, "PCB", "FOOTPRINT")
    cases = []

    def check(name, expect_error, mutate_ev=None, mutate_board=None, radius=NEAR_RADIUS_MIL):
        e = copy.deepcopy(ev)
        b = copy.deepcopy(board)
        if mutate_ev:
            mutate_ev(e)
        if mutate_board:
            mutate_board(b)
        out = build(e, b, fps, sha(PCB), radius)
        hit = any(expect_error in x for x in out["errors"]) if expect_error else not out["errors"]
        cases.append({"name": name, "status": "PASS" if hit else "FAIL",
                      "expect": expect_error or "no provenance error"})

    check("pcb_sha_mismatch_in_baseline", "pcb_sha256 mismatch",
          mutate_ev=lambda e: e["baseline"].update(pcb_sha256="0" * 64))
    check("pcb_sha_mismatch_in_copper", "pcb_sha256 mismatch",
          mutate_ev=lambda e: e["copper"].update(pcb_sha256="0" * 64))
    check("published_rounded_length_tampered", "BLUE length disagrees with published copper.json",
          mutate_ev=lambda e: e["copper"]["track_length_mm"].update(BLUE=99.0))
    # 删一段 BLUE 走线后，重算总长必须同时偏离发布值
    def drop_segment(b):
        k = next(k for k, v in records(b, "LINE").items() if v["netName"] == "BLUE")
        b.pop(("LINE", k))
    check("blue_segment_removed_detected", "BLUE length disagrees with", mutate_board=drop_segment)
    e = copy.deepcopy(ev)
    b = copy.deepcopy(board)
    wide = build(e, b, fps, sha(PCB), radius=400.0)
    cases.append({"name": "near_radius_changes_window", "status": "PASS"
                  if wide["near_region"]["bounds_mil"] != build(ev, board, fps, sha(PCB))["near_region"]["bounds_mil"]
                  else "FAIL", "expect": "window bounds follow explicit radius"})
    check("untampered_baseline_pass", None)
    out = {"schema": "p1-2-stage-a-probes-v1", "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "scope": "isolated copies of inputs and board; real PCB/evidence untouched",
           "probes": cases, "passed": sum(c["status"] == "PASS" for c in cases), "total": len(cases)}
    out["verdict"] = "PASS" if out["passed"] == out["total"] else "FAIL"
    (HERE / "negative_probes.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    ev = {k: load(p) for k, p in INPUTS.items() if k != "pcb"}
    _, board, fps = native(PCB, "PCB", "FOOTPRINT")
    out = build(ev, board, fps, sha(PCB))
    (HERE / "stage_a_geometry.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if a.self_test:
        p = self_test()
        print(f"self-test {p['verdict']} {p['passed']}/{p['total']}")
    print("stage-A:", "OK" if not out["errors"] else out["errors"],
          "| BLUE segs", out["blue"]["segment_count"], "| len_mm", out["blue"]["total_length_mm"],
          "| adjacent vias", len(out["adjacent_vias"]),
          "| min edge gap mil", out["neighbor_net_clearance"]["minimum_edge_to_edge_mil"],
          "| ref gap mm", out["reference_plane_gaps"]["total_gap_length_mm"])
    return 0 if not out["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
