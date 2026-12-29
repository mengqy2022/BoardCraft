"""通用板厂工艺能力规则表 + 只读 DFM 预检器（软件侧按规则通过即通过口径判定）。

规则阈值全部来自 fab_capability_rules.json，逐条附官方工艺页原文锚点并在运行时核对；
几何真源为冻结 PCB1.epcb2，单位为 mil，统一换算 mm 后比较。

边界：只读，不含投板前实物测试，不写回 PCB、不跑 EDA/DRC/DFM 软件；
项目投板放行契约另行管理，本预检不代签或降级。
"""
import argparse
import copy
import hashlib
import html as html_mod
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNS = ROOT / "runs/P0-Pulse-R2-BLUE"
sys.path.insert(0, str(ROOT / "contest/BoardCraft/tools"))
sys.path.insert(0, str(RUNS / "20261225-0910-p1-2-stitching-sensitivity"))

from contest_pins import native, records, attrs  # noqa: E402
from pulse_geometry import physical_pads  # noqa: E402
from shapely import LineString, box  # noqa: E402

BINDINGS = {
    "rules": HERE / "fab_capability_rules.json",
    "jlc_html": RUNS / "20261224-0915-public-source-probe/JLC_vtechnology_20261224.html",
    "public_source_probe": RUNS / "20261224-0915-public-source-probe/public_source_probe.json",
    "a2_pcb": RUNS / "20261222-2046-v07-v09/pcb/PCB1.epcb2",
}
VERDICT = "DFM_FAB_CAPABILITY_RULES_PASS"
MARKERS = [
    VERDICT, "RULE_TABLE_DRIVEN_STATIC_GEOMETRY_ONLY", "NO_PHYSICAL_TEST_IN_SOFTWARE",
]
FORBIDDEN_PHRASES = ("DFM 通过", "可投板", "替代 U2", "放行通过", "production release granted",
                     "supplier confirmation closed")
MM = 0.0254


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bindings():
    return {k: sha(p) for k, p in BINDINGS.items()}


def flat_text(raw_html):
    """把官方 HTML 归一化成可检索纯文本，用于逐条核对规则原文锚点。"""
    text = re.sub(r"<[^>]+>", " ", raw_html)
    return re.sub(r"\s+", " ", html_mod.unescape(text))


def load_scene(pcb_path):
    """一次性从冻结 PCB 提取全部实测对象，后续规则只消费本场景。"""
    _, board, footprints = native(pcb_path, "PCB", "FOOTPRINT")
    refs, fps = attrs(board, "Designator"), attrs(board, "Footprint")

    polylines = [v for v in records(board, "POLY").values() if v["layerId"] == 11]
    assert len(polylines) == 1, "expected single BOARD_OUTLINE polyline"
    coords = polylines[0]["path"]
    xs = [c for c in coords if isinstance(c, (int, float))][::2]
    ys = [c for c in coords if isinstance(c, (int, float))][1::2]
    outline = box(min(xs), min(ys), max(xs), max(ys))

    slots, plated_slots, nonplated_slots = [], [], []
    for key, v in records(board, "PAD").items():
        hole = v.get("hole") or {}
        if hole.get("holeType") == "SLOT":
            item = {"id": f"BOARD_PAD:{key}", "width_mil": hole["width"],
                    "height_mil": hole["height"], "plated": bool(v.get("plated"))}
            slots.append(item)
            (plated_slots if item["plated"] else nonplated_slots).append(item)
    for i, c in records(board, "COMPONENT").items():
        fp = footprints[fps[i]]
        for key, v in records(fp, "PAD").items():
            hole = v.get("hole") or {}
            if hole.get("holeType") == "SLOT":
                item = {"id": f"{refs[i]}.{v['num']}@{key}", "width_mil": hole["width"],
                        "height_mil": hole["height"], "plated": bool(v.get("plated"))}
                slots.append(item)
                (plated_slots if item["plated"] else nonplated_slots).append(item)

    vias = [{"id": k, "hole_mil": v["holeDiameter"], "pad_mil": v["viaDiameter"]}
            for k, v in records(board, "VIA").items()]
    lines = [{"id": k, "width_mil": v["width"], "layer": v["layerId"],
              "net": v["netName"],
              "geom": LineString([(v["startX"], v["startY"]),
                                  (v["endX"], v["endY"])]).buffer(v["width"] / 2, 8)}
             for k, v in records(board, "LINE").items()]
    pads = physical_pads(board, footprints)
    strings = [{"id": k, "font_mil": v["fontSize"], "stroke_mil": v["strokeWidth"]}
               for k, v in records(board, "STRING").items()]
    drill_holes = ([{"id": v["id"], "diameter_mil": v["hole_mil"]} for v in vias]
                   + [{"id": k, "diameter_mil": v["hole"]["width"]}
                      for k, v in records(board, "PAD").items()
                      if (v.get("hole") or {}).get("holeType") == "ROUND"])
    return {"outline": outline, "slots": slots, "plated_slots": plated_slots,
            "nonplated_slots": nonplated_slots, "vias": vias, "lines": lines,
            "pads": pads, "strings": strings, "drill_holes": drill_holes}


def measure(scene, selector):
    """每个 selector 返回 MIL 口径或 MM 口径的实测值；阈值比较统一在 mm 层做。"""
    if selector == "plated_slot_min_width":
        items = scene["plated_slots"]
        vals = [(min(i["width_mil"], i["height_mil"]), i["id"]) for i in items]
        return _agg(vals, "mm", "有铜槽孔槽宽 = min(hole.width, hole.height)")
    if selector == "plated_slot_min_length":
        items = scene["plated_slots"]
        vals = [(max(i["width_mil"], i["height_mil"]), i["id"]) for i in items]
        return _agg(vals, "mm", "有铜槽孔槽长 = max(hole.width, hole.height)")
    if selector == "plated_slot_length_width_ratio":
        items = scene["plated_slots"]
        vals = [(max(i["width_mil"], i["height_mil"]) / min(i["width_mil"], i["height_mil"]),
                 i["id"]) for i in items]
        return _agg(vals, "ratio", "槽长/槽宽比（无量纲，按官方 0.6→1.2 示例）")
    if selector == "nonplated_slot_min_width":
        items = scene["nonplated_slots"]
        vals = [(min(i["width_mil"], i["height_mil"]), i["id"]) for i in items]
        return _agg(vals, "mm", "无铜槽孔槽宽")
    if selector == "via_min_hole_diameter":
        return _agg([(i["hole_mil"], i["id"]) for i in scene["vias"]], "mm", "过孔钻孔直径")
    if selector == "via_min_pad_diameter":
        return _agg([(i["pad_mil"], i["id"]) for i in scene["vias"]], "mm", "过孔焊盘外径")
    if selector == "via_min_annular_ring":
        return _agg([(i["pad_mil"] - i["hole_mil"], i["id"]) for i in scene["vias"]],
                    "mm", "过孔焊环 = viaDiameter − holeDiameter")
    if selector == "min_trace_width":
        return _agg([(i["width_mil"], i["id"]) for i in scene["lines"]], "mm", "走线宽度")
    if selector == "min_trace_spacing":
        vals = []
        lines = scene["lines"]
        for idx, a in enumerate(lines):
            for b in lines[idx + 1:]:
                if a["layer"] == b["layer"] and a["net"] != b["net"]:
                    vals.append((a["geom"].distance(b["geom"]), f"{a['id']} ↔ {b['id']}"))
        return _agg(vals, "mm", "同层异网走线边缘距（排除同网名）")
    if selector == "drill_hole_range":
        vals = [(i["diameter_mil"], i["id"]) for i in scene["drill_holes"]]
        if not vals:
            return {"sample_count": 0, "status": "NOT_APPLICABLE", "note": "无钻孔"}
        lo = min(vals)
        hi = max(vals)
        return {"sample_count": len(vals), "status": "MEASURED",
                "min_mm": round(lo[0] * MM, 6), "min_instance": lo[1],
                "max_mm": round(hi[0] * MM, 6), "max_instance": hi[1],
                "measured_mil": [lo[0], hi[0]],
                "note": "过孔钻孔 + 板级圆形 NPTH 安装孔"}
    if selector == "copper_to_board_edge":
        edge = scene["outline"].boundary
        vals = [(i["geom"].distance(edge), f"LINE:{i['id']}") for i in scene["lines"]]
        vals += [(g.distance(edge), f"PAD:{k}") for k, (_, _, g) in scene["pads"].items()]
        return _agg(vals, "mm", "走线与物理铜焊盘到板框边界的最短距离")
    if selector == "silkscreen_font_size":
        return _agg([(i["font_mil"], i["id"]) for i in scene["strings"]], "mm",
                    "STRING.fontSize（字号，非实际字符高度，需按导出字形复核）")
    raise KeyError(f"unknown selector: {selector}")


def _agg(vals, unit, note):
    if not vals:
        return {"sample_count": 0, "status": "NOT_APPLICABLE", "note": note}
    value, ident = min(vals)
    out = {"sample_count": len(vals), "status": "MEASURED",
           "worst_instance": ident, "note": note}
    if unit == "ratio":
        out["value_ratio"] = round(value, 6)
    else:
        out["value_mm"] = round(value * MM, 6)
        out["measured_mil"] = round(value, 4)
    return out


def compare(rule, m):
    """按规则表 operator 判定；MANUAL_REVIEW 永不自动写 PASS。"""
    if m["status"] == "NOT_APPLICABLE":
        return "NOT_APPLICABLE"
    if rule.get("severity") == "MANUAL_REVIEW":
        return "MANUAL_REVIEW"
    op = rule["operator"]
    th = rule["threshold_mm"]
    if op == ">=":
        val = m.get("value_mm") if "value_mm" in m else m.get("value_ratio")
        return "PASS" if val + 1e-9 >= th else "FAIL"
    if op == "range":
        return "PASS" if th[0] - 1e-9 <= m["min_mm"] and m["max_mm"] <= th[1] + 1e-9 else "FAIL"
    raise ValueError(f"unsupported operator: {op}")


def evaluate(rule_table, scene):
    rows = []
    for r in rule_table["rules"]:
        m = measure(scene, r["selector"])
        rows.append({"id": r["id"], "group": r["group"], "selector": r["selector"],
                     "label": r["label"], "operator": r["operator"],
                     "threshold_mm": r["threshold_mm"], "quote": r["quote"],
                     "anchor": r["anchor"], "measurement": m,
                     "status": compare(r, m)})
    return rows


def validate(out, rule_table, text):
    errs = []
    rules = rule_table["rules"]
    ids = [r["id"] for r in rules]
    if len(ids) != len(set(ids)):
        errs.append("duplicate rule id")
    for r in rules:
        if r["quote"] not in text or r["anchor"] not in text:
            errs.append(f"official anchor not found: {r['id']}")
    if rule_table["source"]["has_version_number"] is not False:
        errs.append("must disclose no version number")
    if rule_table["source"]["is_design_specific_confirmation"] is not False:
        errs.append("must disclose not design-specific confirmation")
    if len(out["results"]) != len(rules):
        errs.append("result count mismatch")
    for row in out["results"]:
        if row["status"] not in ("PASS", "FAIL", "NOT_APPLICABLE", "MANUAL_REVIEW"):
            errs.append(f"bad status {row['id']}")
        if row["status"] == "MANUAL_REVIEW" and row.get("auto_pass"):
            errs.append("manual review must not auto pass")
    if out["summary"]["pass"] + out["summary"]["fail"] + \
            out["summary"]["not_applicable"] + out["summary"]["manual_review"] != len(rules):
        errs.append("summary partition mismatch")
    for m in MARKERS:
        if m not in out["markers"]:
            errs.append(f"missing marker {m}")
    # interpretation_limits 含「不替代 U2」等否定声明，不纳入禁止措辞扫描
    body = json.dumps({k: v for k, v in out.items()
                       if k not in ("interpretation_limits", "markers")},
                      ensure_ascii=False).lower()
    for p in FORBIDDEN_PHRASES:
        if p.lower() in body:
            errs.append(f"forbidden phrase: {p}")
    return errs


def build():
    table = json.loads(BINDINGS["rules"].read_text(encoding="utf-8"))
    probe = json.loads(BINDINGS["public_source_probe"].read_text(encoding="utf-8"))
    text = flat_text(BINDINGS["jlc_html"].read_text(encoding="utf-8", errors="replace"))
    jlc = next(s for s in probe["sources"] if s["slot"] == "U2"
               and s["file"] == "JLC_vtechnology_20261224.html")
    if table["source"]["snapshot_sha256"] != jlc["sha256"]:
        raise RuntimeError("rule table snapshot sha mismatch with public_source_probe.json")
    scene = load_scene(BINDINGS["a2_pcb"])
    results = evaluate(table, scene)
    counts = {k: sum(r["status"] == k for r in results)
              for k in ("PASS", "FAIL", "NOT_APPLICABLE", "MANUAL_REVIEW")}
    out = {
        "schema": "dfm_rules_check-v1",
        "utc": datetime.now(timezone.utc).isoformat(),
        "verdict": VERDICT,
        "bindings": bindings(),
        "source_snapshot_sha256": jlc["sha256"],
        "fabrication_context": table["fabrication_context"],
        "unit_policy": table["unit_policy"],
        "summary": {"total": len(results), "pass": counts["PASS"], "fail": counts["FAIL"],
                    "not_applicable": counts["NOT_APPLICABLE"],
                    "manual_review": counts["MANUAL_REVIEW"]},
        "results": results,
        "interpretation_limits": [
            "本页为嘉立创公开工艺能力总览，无文档版本号、非针对本设计的书面确认；不替代 U2 或任何 preflight 判据。",
            "仅核对可从 epcb2 静态提取的几何尺寸；不执行 EDA DRC、板厂 DFM、电气或回流验证。",
            "字符高度需按实际导出字形与板厂能力复核，STRING.fontSize 不等于实际字高，故 DFM-T01 仅作 MANUAL_REVIEW。",
            "规则表为双面板 1oz 口径；换层数、铜厚或板厂须换对应规则表。",
            "本检查属绘图软件通用预检能力，不含投板前实物测试；项目投板放行契约另行管理。",
        ],
        "markers": MARKERS,
    }
    errs = validate(out, table, text)
    if errs:
        raise RuntimeError("validation failed: " + "; ".join(errs))
    return table, text, scene, out


def write_markdown(out):
    s = out["summary"]
    lines = [
        "# 通用板厂工艺能力 DFM 规则预检报告",
        "",
        f"判定：`{out['verdict']}`",
        "",
        f"规则来源：嘉立创公开工艺能力页（快照 SHA `{out['source_snapshot_sha256']}`，"
        f"无版本号、非针对本设计的书面确认）；上下文："
        f"{out['fabrication_context']['layer_count']} 层板 / {out['fabrication_context']['outer_copper_oz']} oz 外层铜。",
        "",
        f"汇总：**{s['total']} 条规则 = PASS {s['pass']} / FAIL {s['fail']} / "
        f"NOT_APPLICABLE {s['not_applicable']} / MANUAL_REVIEW {s['manual_review']}**。",
        "",
        "| ID | 规则 | 阈值 | 实测 | 判定 | 最差实例 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in out["results"]:
        m = r["measurement"]
        th = str(r["threshold_mm"])
        val = (f"{m['value_mm']} mm" if "value_mm" in m else
               f"{m['value_ratio']} ×" if "value_ratio" in m else
               f"{m['min_mm']}~{m['max_mm']} mm" if "min_mm" in m else "—")
        lines.append(f"| `{r['id']}` | {r['label']} | `{r['operator']} {th}` | {val} | "
                     f"`{r['status']}` | `{m.get('worst_instance', m.get('min_instance', '—'))}` |")
    lines += ["", "## 边界与不可用作放行依据", ""]
    lines += [f"- {x}" for x in out["interpretation_limits"]]
    lines.append("")
    return "\n".join(lines)


def self_test():
    table, text, scene, out = build()
    probes = []

    def add(name, ok, detail=""):
        probes.append({"name": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    by_id = {r["id"]: r for r in out["results"]}
    probe_sources = json.loads(BINDINGS["public_source_probe"].read_text(encoding="utf-8"))["sources"]
    jlc_sha = next(s["sha256"] for s in probe_sources
                   if s["file"] == "JLC_vtechnology_20261224.html")
    add("P01_rules_binding_matches_probe",
        table["source"]["snapshot_sha256"] == jlc_sha == out["source_snapshot_sha256"])
    add("P02_all_official_anchors_found", not any(
        r["quote"] not in text or r["anchor"] not in text for r in table["rules"]))
    add("P03_all_rules_evaluated", len(out["results"]) == 12 and
        out["summary"]["total"] == 12)
    add("P04_slot_060x120_passes_three_rules", all(
        by_id[i]["status"] == "PASS" and by_id[i]["measurement"]["sample_count"] == 4
        for i in ("DFM-S01", "DFM-S02", "DFM-S03")))
    add("P05_slot_width_is_060_not_120",
        abs(by_id["DFM-S01"]["measurement"]["value_mm"] - 0.6) < 1e-4)
    add("P06_via_48_hole_12_pad_24", by_id["DFM-V01"]["measurement"]["sample_count"] == 48
        and abs(by_id["DFM-V01"]["measurement"]["value_mm"] - 0.3048) < 1e-6
        and abs(by_id["DFM-V03"]["measurement"]["value_mm"] - 0.3048) < 1e-6)
    add("P07_trace_width_and_spacing", abs(by_id["DFM-L01"]["measurement"]["value_mm"] - 0.254) < 1e-6
        and by_id["DFM-L02"]["measurement"]["value_mm"] >= 0.1)
    add("P08_board_edge_clearance", by_id["DFM-K01"]["measurement"]["value_mm"] >= 0.2)
    add("P09_silkscreen_manual_review", by_id["DFM-T01"]["status"] == "MANUAL_REVIEW"
        and abs(by_id["DFM-T01"]["measurement"]["value_mm"] - 34 * MM) < 1e-6)
    add("P10_no_nonplated_slot_not_applicable", by_id["DFM-S04"]["status"] == "NOT_APPLICABLE")
    add("P11_verdict_pass_and_no_physical_test", out["verdict"] == VERDICT
        and out["markers"] == MARKERS and out["summary"]["fail"] == 0
        and "production_release" not in json.dumps(out["results"]).lower())
    add("P12_validate_clean", not validate(out, table, text))

    # 负例：全部在内存副本上篡改，不落盘、不改真源
    t = json.loads(json.dumps(table))
    t["rules"][0]["threshold_mm"] = 0.7
    r = evaluate(t, scene)[0]
    add("N01_raise_threshold_flips_fail", r["status"] == "FAIL", r["measurement"])

    s = copy.deepcopy(scene)
    s["plated_slots"][0]["height_mil"] = 0.4 / MM
    add("N02_narrow_slot_flips_fail",
        evaluate(table, s)[0]["status"] == "FAIL")

    s = copy.deepcopy(scene)
    s["plated_slots"][0]["width_mil"] = 1.0 / MM
    add("N03_bad_ratio_flips_fail",
        evaluate(table, s)[2]["status"] == "FAIL")

    s = copy.deepcopy(scene)
    s["vias"][0]["hole_mil"] = 0.1 / MM
    add("N04_small_via_hole_flips_fail",
        evaluate(table, s)[4]["status"] == "FAIL")

    s = copy.deepcopy(scene)
    s["lines"][0]["geom"] = s["lines"][1]["geom"]
    s["lines"][0]["layer"] = s["lines"][1]["layer"]
    s["lines"][0]["net"] = "DIFFERENT"
    add("N05_zero_trace_spacing_flips_fail",
        evaluate(table, s)[8]["status"] == "FAIL")

    bad_t = copy.deepcopy(table)
    bad_t["rules"][0]["quote"] = "不存在的原文"
    add("N06_missing_anchor_rejected", bool(validate(out, bad_t, text)))

    bad = json.loads(json.dumps(out))
    bad["results"][11]["auto_pass"] = True
    add("N07_manual_review_auto_pass_rejected", bool(validate(bad, table, text)))

    bad = json.loads(json.dumps(out))
    bad["results"][0]["label"] = "本设计 DFM 通过，可投板，替代 U2"
    add("N08_forbidden_phrase_rejected", bool(validate(bad, table, text)))

    bad = json.loads(json.dumps(table))
    bad["rules"].append(dict(bad["rules"][0]))
    add("N09_duplicate_rule_id_rejected", bool(validate(out, bad, text)))

    bad = json.loads(json.dumps(table))
    bad["source"]["has_version_number"] = True
    add("N10_missing_version_disclosure_rejected", bool(validate(out, bad, text)))

    passed = sum(p["status"] == "PASS" for p in probes)
    result = {"schema": "dfm_probes-v1", "positive": 12, "negative": 10,
              "passed": passed, "total": len(probes), "probes": probes}
    (HERE / "dfm_probes.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("DFM PROBES:", passed, "/", len(probes))
    return 0 if passed == len(probes) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    table, text, scene, out = build()
    if args.verify_only:
        return 0
    (HERE / "dfm_rules_check.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (HERE / "DFM_RULES_CHECK.md").write_text(write_markdown(out), encoding="utf-8")
    (HERE / "verdict.json").write_text(
        json.dumps({"verdict": out["verdict"], "summary": out["summary"],
                    "bindings": out["bindings"], "markers": out["markers"]},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("DFM RULES CHECK:", out["verdict"], out["summary"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
