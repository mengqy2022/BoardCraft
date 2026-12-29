#!/usr/bin/env python
"""只读校验：典型参数表 / 正式模板 / 演练 case.sif 三者一致且不越红线。

不调用求解器、不写任何主线证据；仅产出 typical_parameters_probes.json。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LEVELS = ("coarse", "fine")
SIF_DIR = "runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/sif"
WORK = HERE / "work"


def sha(p: Path):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def load(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, UnicodeError):
        return {}


def _drill_module():
    spec = importlib.util.spec_from_file_location("drill_local", HERE / "drill.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def template_placeholders(text):
    return sorted(set(re.findall(r"<REQUIRED_[A-Z0-9_]+>", text)))


def validate(root=ROOT, work_root=WORK, strict_verdict=True):
    """返回 (report, errors)。root 可指向隔离副本做负例。"""
    tp = load(Path(root) / "runs/P0-Pulse-R2-BLUE/20261224-1455-p1-2-assumed-condition-drill/typical_parameters.json") \
        if (Path(root) / "runs/P0-Pulse-R2-BLUE/20261224-1455-p1-2-assumed-condition-drill/typical_parameters.json").is_file() \
        else load(HERE / "typical_parameters.json")
    errors = []

    for key, want in (("status", "ENGINEERING_ASSUMPTION_NOT_SOURCED"),
                      ("synthetic_not_physical", True), ("not_evidence", True),
                      ("does_not_fill_formal_template", True)):
        if tp.get(key) != want:
            errors.append(f"marker_{key}_drift")

    params = tp.get("parameters") or []
    mapped = [p.get("placeholder") for p in params]
    if len(params) != 20 or len(set(mapped)) != 20:
        errors.append("parameter_count_not_20_unique")
    for p in params:
        for key in ("placeholder", "group", "sif_keyword", "unit", "status",
                    "basis", "drill_consumption", "drill_counterpart", "unit_of_truth"):
            if key not in p:
                errors.append(f"missing_{key}_{p.get('placeholder')}")
        if p.get("status") not in ("ENGINEERING_ASSUMPTION_NOT_SOURCED",
                                   "TOPOLOGY_CLUE_NOT_SOURCED_EXCITATION"):
            errors.append(f"status_not_not_sourced_{p.get('placeholder')}")
        if p.get("drill_consumption") not in ("direct", "semantic_only", "partial", "not_consumed"):
            errors.append(f"bad_consumption_{p.get('placeholder')}")
    # U2.30 是已知拓扑线索，不许降级成"假设生成的值"
    u2 = next((p for p in params if p.get("placeholder") == "<REQUIRED_A3_2_SOURCE_PAD>"), {})
    if u2.get("typical_value") != "U2.30" or u2.get("status") != "TOPOLOGY_CLUE_NOT_SOURCED_EXCITATION":
        errors.append("topology_clue_downgraded")
    if len(tp.get("redlines") or []) < 6:
        errors.append("missing_redlines")

    # 占位符集合必须与正式模板实际内容一致
    for lv in LEVELS:
        f = Path(root) / f"{SIF_DIR}/{lv}/case.sif"
        if not f.is_file():
            errors.append(f"formal_template_missing_{lv}")
            continue
        t = f.read_text(encoding="utf-8")
        actual = template_placeholders(t)
        if actual != sorted(mapped):
            errors.append(f"placeholder_set_mismatch_{lv}")
        if any(x in t for x in ("ASSUMED_COPPER_SYNTHETIC", "5.960e+07", "59600000",
                                "Static Current", "StatCurrentSolve", "assumed_case.vtu",
                                "Real 1000000.0")):
            errors.append(f"assumed_value_leaked_into_formal_template_{lv}")

    # 演练 case.sif 必须由 assumed_inputs.json 经 drill.render_sif() 唯一生成
    try:
        expected = _drill_module().render_sif()
    except Exception as exc:  # noqa: BLE001
        expected = ""
        errors.append(f"render_sif_failed:{exc}")
    for lv in LEVELS:
        c = work_root / lv / "case.sif"
        if not c.is_file():
            errors.append(f"drill_case_missing_{lv}")
            continue
        text = c.read_text(encoding="utf-8")
        if text != expected:
            errors.append(f"drill_case_not_rendered_from_assumed_inputs_{lv}")
        if "<REQUIRED_" in text:
            errors.append(f"placeholder_in_drill_case_{lv}")
        if "SYNTHETIC_NOT_PHYSICAL" not in text or "NOT_EVIDENCE" not in text:
            errors.append(f"drill_case_marker_missing_{lv}")
    a, b = (work_root / lv / "case.sif" for lv in LEVELS)
    if a.is_file() and b.is_file() and a.read_bytes() != b.read_bytes():
        errors.append("two_levels_case_diverged")

    # 已真跑的那一版 case.sif 必须与 verdict 绑定一致
    if strict_verdict:
        v = load(HERE / "verdict.json")
        for lv in LEVELS:
            got = sha(work_root / lv / "case.sif")
            want = (v.get("levels") or {}).get(lv, {}).get("case_sha256")
            if want and got != want:
                errors.append(f"verdict_case_sha_mismatch_{lv}")

    if (HERE / "solve_result.json").is_file():
        errors.append("solve_result_written")
    report = {
        "parameter_count": len(params),
        "placeholder_set_ok": not any("placeholder_set_mismatch" in e for e in errors),
        "formal_template_untouched": not any("leaked_into_formal" in e or "placeholder_set_mismatch" in e
                                             for e in errors),
        "drill_case_rendered_from_assumed_inputs": not any("not_rendered" in e for e in errors),
        "two_levels_case_identical": "two_levels_case_diverged" not in errors,
        "case_sha256": {lv: sha(work_root / lv / "case.sif") for lv in LEVELS},
    }
    return report, errors


def self_test():
    cases = []

    def add(name, cond, detail=""):
        cases.append({"name": name, "status": "PASS" if cond else "FAIL", "detail": str(detail)[:180]})

    rep, errs = validate()
    add("real_clean", not errs, ",".join(errs))
    for k, v in rep.items():
        if isinstance(v, bool):
            add("real_" + k, v)
    add("real_20_parameters", rep["parameter_count"] == 20)

    with tempfile.TemporaryDirectory() as td:
        sand = Path(td)
        # 复制正式模板 + 本目录文件 + work 结构，构造可篡改副本
        for lv in LEVELS:
            src = ROOT / f"{SIF_DIR}/{lv}/case.sif"
            dst = sand / f"{SIF_DIR}/{lv}/case.sif"
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        d = sand / "runs/P0-Pulse-R2-BLUE/20261224-1455-p1-2-assumed-condition-drill"
        d.mkdir(parents=True, exist_ok=True)
        for name in ("typical_parameters.json", "assumed_inputs.json", "drill.py"):
            shutil.copy2(HERE / name, d / name)
        w = sand / "work"
        for lv in LEVELS:
            (w / lv).mkdir(parents=True, exist_ok=True)
            shutil.copy2(WORK / lv / "case.sif", w / lv / "case.sif")
        add("sandbox_clean", not validate(sand, w, strict_verdict=False)[1])

        def neg(name, mutate, undo, expect):
            mutate()
            _, e = validate(sand, w, strict_verdict=False)
            add("reject_" + name, any(expect in x for x in e), ",".join(e)[:160])
            undo()

        tp_path = d / "typical_parameters.json"
        orig_tp = tp_path.read_bytes()
        co_path = sand / f"{SIF_DIR}/coarse/case.sif"
        orig_tpl = co_path.read_bytes()
        case_path = w / "coarse" / "case.sif"
        orig_case = case_path.read_bytes()
        sr = HERE / "solve_result.json"

        def drop_one():
            x = load(tp_path)
            x["parameters"] = x["parameters"][:-1]
            tp_path.write_text(json.dumps(x, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        neg("missing_parameter", drop_one, lambda: tp_path.write_bytes(orig_tp), "parameter_count_not_20_unique")

        def fake_sourced():
            x = load(tp_path)
            x["parameters"][0]["status"] = "SOURCED"
            tp_path.write_text(json.dumps(x, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        neg("status_sourced", fake_sourced, lambda: tp_path.write_bytes(orig_tp), "status_not_not_sourced")

        def downgrade_clue():
            x = load(tp_path)
            next(p for p in x["parameters"]
                 if p["placeholder"] == "<REQUIRED_A3_2_SOURCE_PAD>")["status"] = "ENGINEERING_ASSUMPTION_NOT_SOURCED"
            tp_path.write_text(json.dumps(x, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        neg("topology_clue_downgraded", downgrade_clue, lambda: tp_path.write_bytes(orig_tp),
            "topology_clue_downgraded")

        def fill_template():
            co_path.write_text(orig_tpl.decode("utf-8").replace("<REQUIRED_A1_DK>", "4.3"), encoding="utf-8")
        neg("assumed_value_in_formal_template", fill_template, lambda: co_path.write_bytes(orig_tpl),
            "placeholder_set_mismatch_coarse")

        def inject_placeholder():
            case_path.write_text(orig_case.decode("utf-8") + "\n! <REQUIRED_A1_DK>\n", encoding="utf-8")
        neg("placeholder_in_drill_case", inject_placeholder, lambda: case_path.write_bytes(orig_case),
            "placeholder_in_drill_case")

        def drift_case_value():
            case_path.write_text(orig_case.decode("utf-8").replace("5.960e+07", "5.000e+07"), encoding="utf-8")
        neg("case_value_drift_from_assumed_inputs", drift_case_value, lambda: case_path.write_bytes(orig_case),
            "not_rendered_from_assumed_inputs")

        def strip_markers():
            case_path.write_text(orig_case.decode("utf-8").replace("SYNTHETIC_NOT_PHYSICAL", "X"), encoding="utf-8")
        neg("case_marker_stripped", strip_markers, lambda: case_path.write_bytes(orig_case),
            "drill_case_marker_missing")

        def two_levels_diverge():
            (w / "fine" / "case.sif").write_bytes(orig_case + b"! DIVERGE\n")
        neg("two_levels_diverged", two_levels_diverge,
            lambda: shutil.copy2(WORK / "fine" / "case.sif", w / "fine" / "case.sif"),
            "two_levels_case_diverged")

        def delete_case():
            case_path.unlink()
        neg("missing_drill_case", delete_case, lambda: case_path.write_bytes(orig_case), "drill_case_missing_coarse")

    # solve_result 是全局红线，单独用文件存在性模拟
    def fake_solve_result():
        sr.write_text("{}", encoding="utf-8")
        try:
            _, e = validate()
            add("reject_solve_result_written", any("solve_result_written" in x for x in e), ",".join(e)[:160])
        finally:
            sr.unlink(missing_ok=True)
    fake_solve_result()

    passed = sum(1 for c in cases if c["status"] == "PASS")
    out = {"schema": "p1-2-typical-parameters-probes-v1",
           "scope": "tempdir fixtures + read-only real evidence checks",
           "passed": passed, "total": len(cases),
           "verdict": "PASS" if passed == len(cases) else "FAIL", "cases": cases}
    (HERE / "typical_parameters_probes.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"self-test: {passed}/{len(cases)} {out['verdict']}")
    for c in cases:
        if c["status"] == "FAIL":
            print("  FAIL", c["name"], c["detail"])
    return 0 if passed == len(cases) else 1


def main():
    if "--self-test" in sys.argv:
        return self_test()
    rep, errs = validate()
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    print(f"errors={len(errs)}")
    for e in errs:
        print("  ERROR", e)
    return 0 if not errs else 2


if __name__ == "__main__":
    sys.exit(main())
