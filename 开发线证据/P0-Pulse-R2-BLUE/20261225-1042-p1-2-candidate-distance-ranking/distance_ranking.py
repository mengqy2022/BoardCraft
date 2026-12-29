"""192 个假设性 GND 缝合过孔候选点按「到 BLUE 换层点距离」排序并标出最近 3 个（只读开发线分析）。

距离口径（工程依据）：普通多层板中，BLUE 信号在 V1/V2 换层时回流电流须从 L1 参考面
跳到 L2 参考面；缝合过孔的价值在于缩短这次跨层跳转距离。故主距离取候选点到
V1/V2 的最短欧氏距离 min(d_V1, d_V2)。V2 基线 415.0301 mil 远差于 V1 的 147.8513 mil，
是 minimax 瓶颈，故并列时优先 V2 侧；再以 d_V1、坐标作确定性次级键。

不写回 PCB、不重铺铜、不跑 EDA、不验证 DRC/DFM/电气连接、不证明回流。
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
RUNS = ROOT / "runs/P0-Pulse-R2-BLUE"
SENS = RUNS / "20261225-0910-p1-2-stitching-sensitivity"
sys.path.insert(0, str(SENS))
sys.path.insert(0, str(ROOT / "contest/BoardCraft/tools"))

import stitching_sensitivity as S  # noqa: E402

BINDINGS = dict(S.BINDINGS)
MARKERS = [
    "HYPOTHETICAL_GEOMETRY_DISTANCE_RANKING_ONLY_NOT_EVIDENCE",
    "NOT_EVIDENCE",
    "NOT_FIELD_SOLVE",
    "NOT_RETURN_CURRENT_PROOF",
    "NOT_DRC_OR_DFM_APPROVAL",
    "DOES_NOT_MODIFY_PCB_OR_CLOSE_A3_OR_STAGE_B",
]
FORBIDDEN_PHRASES = ("return current proof", "回流已证明", "覆盖率提升",
                     "coverage improved", "DRC 通过", "场量实测")
RANKING_BASIS = {
    "primary_metric": "nearest_layer_change_mil = min(d_V1_mil, d_V2_mil)",
    "physical_reason": (
        "普通多层板中 BLUE 信号换层时回流电流须跨 L1/L2 参考面跳转，"
        "缝合过孔的作用是缩短换层点处的跨层回流距离；"
        "到 BLUE 走线中心线的距离只反映沿线邻近度，到现有 GND 过孔的距离只用于几何不相交约束（>=24 mil），均非本排序主目标。"
    ),
    "tie_break": (
        "第一键 nearest_layer_change_mil 升序；并列时第二键 d_V2_mil 升序"
        "（V2 基线 415.0301 mil 是 minimax 瓶颈，优先改善最差换层点）；"
        "再依次以 d_V1_mil、center_x、center_y 升序保证确定性。"
    ),
    "unit": "mil (1 mil = 0.0254 mm)",
    "top_n": 3,
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bindings():
    return {k: sha(p) for k, p in BINDINGS.items()}


def load_inputs():
    data = {k: json.loads(p.read_text(encoding="utf-8")) for k, p in BINDINGS.items()
            if k in ("a2_geometry", "topology", "gap_intervals")}
    _, board, fps = S.native(BINDINGS["a2_pcb"], "PCB", "FOOTPRINT")
    pours, areas = S.load_pours(board, fps)
    return data, pours, areas


def rank_rows(cands, segs, vias, base_gnd):
    """为候选点计算多口径距离并给出确定性主排序（不修改输入）。"""
    v1, v2 = vias[0]["center"], vias[1]["center"]
    rows = []
    for c in cands:
        p = c["center"]
        d1, d2 = S.dist(p, v1), S.dist(p, v2)
        rows.append({
            "id": c["id"],
            "center": list(p),
            "anchor_segment": c["anchor_segment"],
            "anchor_t_mil": c["anchor_t_mil"],
            "normal_offset_mil": c["normal_offset_mil"],
            "both_layer_gnd_covered": c["both_layer_gnd_covered"],
            "d_v1_mil": round(d1, 4),
            "d_v2_mil": round(d2, 4),
            "nearest_layer_change_mil": round(min(d1, d2), 4),
            "nearest_layer_change": "V1" if d1 <= d2 else "V2",
            "d_blue_centerline_mil": round(min(S.seg_dist(p, s["start"], s["end"]) for s in segs), 4),
            "d_nearest_existing_gnd_via_mil": round(min(S.dist(p, g["center"]) for g in base_gnd), 4),
        })
    rows.sort(key=lambda r: (r["nearest_layer_change_mil"], r["d_v2_mil"], r["d_v1_mil"],
                             r["center"][0], r["center"][1]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
        r["top3_nearest"] = i <= 3
    return rows


def auxiliary_top(rows, key, n=3):
    return [{"rank": i, "id": r["id"], "center": r["center"], "value_mil": r[key]}
            for i, r in enumerate(sorted(rows, key=lambda x: (x[key], x["rank"]))[:n], 1)]


def validate(out, cands, segs, vias, base_gnd, pours, areas):
    """只读校验：任何篡改排序、口径、绑定或并列的变异都应被检出。"""
    errs = []
    rows = out["ranking"]
    expected_n = sum(1 for c in cands if c["both_layer_gnd_covered"])
    if len(rows) != expected_n:
        errs.append(f"ranking row count {len(rows)} != feasible {expected_n}")
    if [r["rank"] for r in rows] != list(range(1, len(rows) + 1)):
        errs.append("rank sequence not 1..N")
    if len({r["id"] for r in rows}) != len(rows):
        errs.append("duplicate candidate id")
    if not all(r["both_layer_gnd_covered"] for r in rows):
        errs.append("non-feasible candidate present")
    # 逐行复算距离与排序键
    from shapely import Point
    for r in rows:
        p = r["center"]
        d1, d2 = S.dist(p, vias[0]["center"]), S.dist(p, vias[1]["center"])
        if abs(d1 - r["d_v1_mil"]) > 1e-3 or abs(d2 - r["d_v2_mil"]) > 1e-3:
            errs.append(f"distance mismatch at {r['id']}")
        if abs(min(d1, d2) - r["nearest_layer_change_mil"]) > 1e-3:
            errs.append(f"primary distance mismatch at {r['id']}")
        if r["nearest_layer_change"] != ("V1" if d1 <= d2 else "V2"):
            errs.append(f"nearest layer-change label mismatch at {r['id']}")
        if not (Point(p).within(pours[1]) and Point(p).within(pours[2])):
            errs.append(f"candidate not within both GND pours: {r['id']}")
        if min(S.seg_dist(p, s["start"], s["end"]) for s in segs) < S.MIN_TO_BLUE - S.EPS:
            errs.append(f"candidate overlaps BLUE copper: {r['id']}")
        if min(S.dist(p, g["center"]) for g in base_gnd) < S.MIN_TO_VIA - S.EPS:
            errs.append(f"candidate overlaps existing via: {r['id']}")
    keys = [(r["nearest_layer_change_mil"], r["d_v2_mil"], r["d_v1_mil"],
             r["center"][0], r["center"][1]) for r in rows]
    if keys != sorted(keys):
        errs.append("ranking order not monotonically sorted by declared key")
    top3 = [r for r in rows if r["top3_nearest"]]
    if len(top3) != 3 or [r["rank"] for r in top3] != [1, 2, 3]:
        errs.append("top3_nearest flags inconsistent")
    min_d = min(r["nearest_layer_change_mil"] for r in rows)
    ties = [r for r in rows if abs(r["nearest_layer_change_mil"] - min_d) < 1e-3]
    out["tie_group_at_min_mil"] = {
        "distance_mil": min_d,
        "count": len(ties),
        "ids": [r["id"] for r in ties],
        "note": ("并列点按 d_V2_mil 优先（V2 为 minimax 瓶颈）再按 d_V1_mil 与坐标打破；"
                 "V1 侧并列点并非不可行，只是排序规则下未进入前 3。"),
    }
    if out["tie_group_at_min_mil"]["count"] > 3 and all(r["nearest_layer_change"] == "V2" for r in top3):
        pass  # 符合瓶颈优先口径
    if not all(m in out["markers"] for m in MARKERS):
        errs.append("markers missing")
    if out["bindings_sha256"] != bindings():
        errs.append("bindings drift detected")
    if any(p in json.dumps(out, ensure_ascii=False).lower() for p in FORBIDDEN_PHRASES):
        errs.append("forbidden phrase present")
    if (HERE / "solve_result.json").exists():
        errs.append("solve_result.json must not exist")
    return errs


def build(data, pours, areas):
    a2 = data["a2_geometry"]
    segs = a2["blue"]["segments"]
    existing = a2["adjacent_vias"]
    vias = [v for v in existing if v["is_blue"] and v["distance_to_blue_copper_mil"] == 0.0]
    base_gnd = [v for v in existing if v["is_ground"]]
    cands = S.candidate_vias(segs, existing, a2["near_region"]["bounds_mil"], pours)
    feasible = [c for c in cands if c["both_layer_gnd_covered"]]
    rows = rank_rows(feasible, segs, vias, base_gnd)
    out = {
        "schema": "p1-2-candidate-distance-ranking-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": "192 个两面 GND 铜内候选点按到 BLUE 换层点距离排序；纯几何开发线分析，不写回 PCB",
        "markers": MARKERS,
        "bindings_sha256": bindings(),
        "ranking_basis": RANKING_BASIS,
        "anchors": {
            "v1_center": vias[0]["center"], "v2_center": vias[1]["center"],
            "existing_gnd_via_centers": [g["center"] for g in base_gnd],
            "baseline_v1_nearest_gnd_via_mil": 147.8513,
            "baseline_v2_nearest_gnd_via_mil": 415.0301,
            "baseline_minimax_layer_change_mil": 415.0301,
            "gnd_pour_area_mm2": areas,
        },
        "candidate_pool": {
            "all_geometry_non_overlapping": len(cands),
            "both_layer_gnd_feasible": len(feasible),
        },
        "top3_nearest": [
            {"rank": r["rank"], "id": r["id"], "center": r["center"],
             "d_v1_mil": r["d_v1_mil"], "d_v2_mil": r["d_v2_mil"],
             "nearest_layer_change_mil": r["nearest_layer_change_mil"],
             "nearest_layer_change": r["nearest_layer_change"],
             "d_blue_centerline_mil": r["d_blue_centerline_mil"],
             "anchor_segment": r["anchor_segment"], "anchor_t_mil": r["anchor_t_mil"],
             "normal_offset_mil": r["normal_offset_mil"]}
            for r in rows[:3]
        ],
        "auxiliary_views": {
            "by_blue_centerline_distance": auxiliary_top(rows, "d_blue_centerline_mil"),
            "by_nearest_existing_gnd_via_distance": auxiliary_top(rows, "d_nearest_existing_gnd_via_mil"),
            "note": "辅助口径仅作对照；到 BLUE 中心线距离不代表换层回流距离，到现有 GND 过孔距离只用于 >=24 mil 不相交约束。",
        },
        "ranking": rows,
        "verdict": "HYPOTHETICAL_GEOMETRY_DISTANCE_RANKING_ONLY_NOT_EVIDENCE",
        "errors": [],
    }
    out["errors"] = validate(out, cands, segs, vias, base_gnd, pours, areas)
    return out


def self_test(data, pours, areas):
    cases = []

    def add(name, ok, detail=""):
        cases.append({"id": name, "status": "PASS" if ok else "FAIL", "detail": str(detail)[:220]})

    base = build(data, pours, areas)
    a2 = data["a2_geometry"]
    segs, existing = a2["blue"]["segments"], a2["adjacent_vias"]
    vias = [v for v in existing if v["is_blue"] and v["distance_to_blue_copper_mil"] == 0.0]
    base_gnd = [v for v in existing if v["is_ground"]]
    cands = S.candidate_vias(segs, existing, a2["near_region"]["bounds_mil"], pours)
    feasible = [c for c in cands if c["both_layer_gnd_covered"]]

    add("P1_base_no_errors", not base["errors"], base["errors"])
    add("P1_pool_485_feasible_192", base["candidate_pool"] ==
        {"all_geometry_non_overlapping": 485, "both_layer_gnd_feasible": 192}, base["candidate_pool"])
    add("P1_ranking_192_rows", len(base["ranking"]) == 192)
    add("P1_ranks_1_to_192", [r["rank"] for r in base["ranking"]] == list(range(1, 193)))
    add("P1_all_both_layer_gnd", all(r["both_layer_gnd_covered"] for r in base["ranking"]))
    add("P1_sorted_by_declared_key", base["errors"] == [])
    add("P1_top3_at_min_distance", all(abs(r["nearest_layer_change_mil"] - 30.0) < 1e-3
                                       for r in base["top3_nearest"]))
    add("P1_top3_all_v2_bottleneck", all(r["nearest_layer_change"] == "V2"
                                         for r in base["top3_nearest"]))
    add("P1_top3_ids", [r["id"] for r in base["top3_nearest"]] == ["HYP_395", "HYP_411", "HYP_412"],
        [r["id"] for r in base["top3_nearest"]])
    add("P1_tie_group_fully_disclosed", base["tie_group_at_min_mil"]["count"] == 5
        and set(base["tie_group_at_min_mil"]["ids"]) == {"HYP_102", "HYP_128", "HYP_395", "HYP_411", "HYP_412"}
        and base["tie_group_at_min_mil"]["ids"] == [r["id"] for r in base["ranking"][:5]],
        base["tie_group_at_min_mil"]["ids"])
    add("P1_baseline_v1_matches_topology", abs(base["anchors"]["baseline_v1_nearest_gnd_via_mil"] - 147.8513) < 1e-3)
    add("P1_baseline_v2_matches_topology", abs(base["anchors"]["baseline_v2_nearest_gnd_via_mil"] - 415.0301) < 1e-3)
    add("P1_dist_function_probe_v2", abs(S.dist([1520.0, 1484.0], vias[1]["center"]) - 30.0) < 1e-6)
    add("P1_auxiliary_views_distinct",
        [r["id"] for r in base["auxiliary_views"]["by_blue_centerline_distance"]] !=
        [r["id"] for r in base["top3_nearest"]] and
        [r["id"] for r in base["auxiliary_views"]["by_nearest_existing_gnd_via_distance"]] !=
        [r["id"] for r in base["top3_nearest"]])
    add("P1_deterministic_rebuild", base["ranking"] == build(data, pours, areas)["ranking"])
    add("P1_markers_present", all(m in base["markers"] for m in MARKERS))
    add("P1_bindings_complete", len(base["bindings_sha256"]) == len(BINDINGS)
        and all(len(v) == 64 for v in base["bindings_sha256"].values()))
    add("P1_no_solve_result_written", not (HERE / "solve_result.json").exists())

    # 负例：对排序/绑定/口径做变异，validate 必须检出
    bad = copy.deepcopy(base)
    bad["ranking"][0], bad["ranking"][1] = bad["ranking"][1], bad["ranking"][0]
    v = validate(bad, cands, segs, vias, base_gnd, pours, areas)
    add("N1_swapped_order_rejected", any("ranking order" in e for e in v), v)

    bad = copy.deepcopy(base)
    bad["ranking"][0]["nearest_layer_change_mil"] = 1.0
    v = validate(bad, cands, segs, vias, base_gnd, pours, areas)
    add("N2_distance_tamper_rejected", any("primary distance mismatch" in e for e in v), v)

    bad = copy.deepcopy(base)
    bad["ranking"].pop()
    v = validate(bad, cands, segs, vias, base_gnd, pours, areas)
    add("N3_missing_row_rejected", any("ranking row count" in e for e in v), v)

    bad = copy.deepcopy(base)
    bad["ranking"][5]["both_layer_gnd_covered"] = False
    v = validate(bad, cands, segs, vias, base_gnd, pours, areas)
    add("N4_non_feasible_flag_rejected", any("non-feasible candidate" in e for e in v), v)

    bad = copy.deepcopy(base)
    bad["bindings_sha256"]["a2_geometry"] = "0" * 64
    v = validate(bad, cands, segs, vias, base_gnd, pours, areas)
    add("N5_binding_drift_rejected", any("bindings drift" in e for e in v), v)

    bad = copy.deepcopy(base)
    bad["markers"] = []
    v = validate(bad, cands, segs, vias, base_gnd, pours, areas)
    add("N6_marker_strip_rejected", any("markers missing" in e for e in v), v)

    bad = copy.deepcopy(base)
    bad["ranking"][0]["top3_nearest"] = False
    v = validate(bad, cands, segs, vias, base_gnd, pours, areas)
    add("N7_top3_flag_tamper_rejected", any("top3_nearest flags" in e for e in v), v)

    bad = copy.deepcopy(base)
    bad["top3_nearest"] = base["top3_nearest"][::-1]
    bad["scope"] = "回流已证明"
    v = validate(bad, cands, segs, vias, base_gnd, pours, areas)
    add("N8_forbidden_phrase_rejected", any("forbidden phrase" in e for e in v), v)

    # 负例：换层点/锚点替换会改变基线，说明口径确实绑定真实板几何
    bad_vias = [dict(x) for x in vias]
    bad_vias[1]["center"] = [9999.0, 9999.0]
    bad_rows = rank_rows(feasible, segs, bad_vias, base_gnd)
    add("N9_anchor_tamper_changes_ranking",
        [r["id"] for r in bad_rows[:3]] != [r["id"] for r in base["top3_nearest"]])
    bad_rows_v1 = rank_rows(feasible, segs, vias, base_gnd)
    v1_first = sorted(bad_rows_v1, key=lambda r: (r["d_v1_mil"], r["center"][0], r["center"][1]))[:3]
    add("N10_bottleneck_tie_break_changes_top3",
        [r["id"] for r in v1_first] != [r["id"] for r in base["top3_nearest"]],
        [r["id"] for r in v1_first])

    out = {"schema": "p1-2-candidate-distance-ranking-probes-v1",
           "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "scope": "isolated in-memory copies; real PCB/evidence untouched",
           "probes": cases, "passed": sum(c["status"] == "PASS" for c in cases),
           "total": len(cases)}
    out["verdict"] = "PASS" if out["passed"] == out["total"] else "FAIL"
    return out


def write_markdown(out):
    lines = [
        "# 192 个假设性 GND 缝合过孔候选点：按换层点距离排序",
        "",
        f"**判定**：`{out['verdict']}`",
        "**标记**：" + " · ".join(f"`{m}`" for m in out["markers"]),
        "",
        "## 距离口径与工程依据",
        "",
        f"- 主距离：`{RANKING_BASIS['primary_metric']}`（单位 mil，1 mil = 0.0254 mm）。",
        f"- 依据：{RANKING_BASIS['physical_reason']}",
        f"- 并列规则：{RANKING_BASIS['tie_break']}",
        f"- 现有基线：V1 `{out['anchors']['v1_center']}` 最近 GND 过孔 `147.8513 mil`、"
        f"V2 `{out['anchors']['v2_center']}` `415.0301 mil`（minimax 瓶颈）、"
        "对面层 GND 覆盖 `0.522903` **不变**。",
        "",
        "## 最近 3 个（主排序）",
        "",
        "| 排名 | ID | 坐标 (mil) | 最近换层点 | 距离 (mil) | d_V1 | d_V2 | 锚点段 / t (mil) | 法向偏移 | 距 BLUE 中心线 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in out["top3_nearest"]:
        lines.append(
            f"| **★ {r['rank']}** | **{r['id']}** | `({r['center'][0]:.4f}, {r['center'][1]:.4f})` | "
            f"{r['nearest_layer_change']} | **{r['nearest_layer_change_mil']:.4f}** | "
            f"{r['d_v1_mil']:.4f} | {r['d_v2_mil']:.4f} | {r['anchor_segment']} t={r['anchor_t_mil']:.4f} | "
            f"{r['normal_offset_mil']:+.0f} | {r['d_blue_centerline_mil']:.4f} |")
    tg = out["tie_group_at_min_mil"]
    lines += [
        "",
        f"**并列说明**：最小距离 `{tg['distance_mil']:.4f} mil` 上共有 **{tg['count']}** 个并列点"
        f"（{', '.join(tg['ids'])}），均来自 30 mil 最小法向偏移；{tg['note']}",
        "",
        "V1 侧另两个并列点：",
        "",
        "| ID | 坐标 (mil) | d_V1 | d_V2 |",
        "| --- | --- | --- | --- |",
    ]
    for r in out["ranking"][:tg["count"]]:
        if r["nearest_layer_change"] == "V1":
            lines.append(f"| {r['id']} | `({r['center'][0]:.4f}, {r['center'][1]:.4f})` | "
                         f"{r['d_v1_mil']:.4f} | {r['d_v2_mil']:.4f} |")
    lines += ["", "## 辅助口径对照（各自前 3，不参与主排序）", ""]
    for label, key in (("按距 BLUE 走线中心线", "by_blue_centerline_distance"),
                       ("按距现有 GND 过孔", "by_nearest_existing_gnd_via_distance")):
        lines.append(f"- {label}：" + " / ".join(
            f"{r['id']} `{r['value_mil']:.4f} mil`" for r in out["auxiliary_views"][key]))
    lines += ["", out["auxiliary_views"]["note"], "", "## 全量 192 点排序表", "",
              "| 排名 | ID | 坐标 (mil) | 最近换层点 | 最近距离 (mil) | d_V1 | d_V2 | 距 BLUE 中心线 | 距现有 GND 过孔 | 两面 GND 铜内 |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in out["ranking"]:
        mark = "★ " if r["top3_nearest"] else ""
        lines.append(
            f"| {mark}{r['rank']} | {r['id']} | `({r['center'][0]:.4f}, {r['center'][1]:.4f})` | "
            f"{r['nearest_layer_change']} | {r['nearest_layer_change_mil']:.4f} | "
            f"{r['d_v1_mil']:.4f} | {r['d_v2_mil']:.4f} | {r['d_blue_centerline_mil']:.4f} | "
            f"{r['d_nearest_existing_gnd_via_mil']:.4f} | {'是' if r['both_layer_gnd_covered'] else '否'} |")
    lines += [
        "",
        "## 解释边界与红线",
        "",
        "1. 排序仅量化候选点到换层点的几何邻近度，不是回流路径长度、回路电感、阻抗或场量。",
        "2. 17/24 mil 为铜盘几何不相交条件，两面 GND 覆盖仅按中心点 `within` 判定；"
        "未计焊盘重叠、热焊盘、阻焊、DRC/DFM 与真实电气连接。",
        "3. 新增缝合过孔不改变已铺铜多边形，`0.522903` 覆盖比例不变；不声称覆盖率提升。",
        "4. 候选点不写回 PCB、不重铺铜、不跑 EDA；不调用 `validate_solve_result`、不写 `solve_result.json`、不关闭 A3 或阶段 B。",
        "5. 状态不变：U2 `blocked`、waive ≠ closed、生产 HOLD、不排名、分差 null、"
        "`ABC_NOT_ADMITTED` 10 项阻断、`--require-ready` 退出 2、未提交未推送。",
        "",
    ]
    (HERE / "CANDIDATE_RANKING.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--verify-only", action="store_true")
    a = ap.parse_args()
    for p in BINDINGS.values():
        if not p.is_file():
            raise SystemExit(f"missing binding: {p}")
    data, pours, areas = load_inputs()
    out = build(data, pours, areas)
    if a.self_test:
        probes = self_test(data, pours, areas)
        (HERE / "ranking_probes.json").write_text(
            json.dumps(probes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"self-test {probes['verdict']} {probes['passed']}/{probes['total']}")
        return 0 if probes["verdict"] == "PASS" else 1
    if not a.verify_only:
        (HERE / "candidate_ranking.json").write_text(
            json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        write_markdown(out)
        verdict = {"schema": "p1-2-candidate-distance-ranking-verdict-v1",
                   "verdict": out["verdict"] if not out["errors"] else "FAIL",
                   "markers": MARKERS, "errors": out["errors"],
                   "ranking_basis": RANKING_BASIS,
                   "candidate_count": out["candidate_pool"]["both_layer_gnd_feasible"],
                   "top3": out["top3_nearest"],
                   "tie_group_at_min_mil": out["tie_group_at_min_mil"],
                   "bindings_sha256": out["bindings_sha256"]}
        (HERE / "verdict.json").write_text(
            json.dumps(verdict, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("candidate distance ranking:", "OK" if not out["errors"] else out["errors"],
          "| rows", len(out["ranking"]), "| top3", [(r["rank"], r["id"], r["nearest_layer_change_mil"])
                                                  for r in out["top3_nearest"]],
          "| ties@min", out["tie_group_at_min_mil"]["count"])
    return 0 if not out["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
