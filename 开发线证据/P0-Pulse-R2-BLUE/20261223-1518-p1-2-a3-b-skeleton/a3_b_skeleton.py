#!/usr/bin/env python3
"""P1-2 A3 参数化槽位 + B 场求解参数化骨架（纯离线，不执行场求解）。

用户 2026-12-23 15:18 明示的 GND 结构口径作为显式模型假设登记：
  1) 节点连线阶段不刻意使用过孔连接 GND 节点；
  2) 两层板顶/底层均铺 GND 铜，过孔连接两面铜片即可完成设备 GND 布局。
该口径描述拓扑/直流连续性，不替代高频回流阻抗、回路面积或 EMC 结论，
也不替代 A1 板厂能力原件、A3 有依据激励数值、B 两档网格收敛与 C 实测/DFM。

主输出 a3_b_skeleton.json：参数槽位 value 全 null、B 状态 NOT_EXECUTED。
--self-test 输出 skeleton_probes.json：校验器正/负例探针，在临时目录执行，真实证据只读。
"""
import argparse
import copy
import hashlib
import json
import math
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
STAGE_A_DIR = ROOT / "runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a"
PLAN_DIR = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2350-p1-2-plan"
STAGE_DIR = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09"
EXPECTED_PCB_SHA = "2e186399c2d2df3456c3bb820daac289cdf39eb3c32e5c9359c0058f2a280ab3"
SCHEMA = "p1-2-a3-b-parameter-skeleton-v1"
RESULT_SCHEMA = "p1-2-blue-return-solve-result-v1"
QUANTITIES = ("return_impedance_ohm", "peak_current_density_A_per_m2", "return_path_length_mm")
INPUTS = {
    "pcb": STAGE_DIR / "pcb/PCB1.epcb2",
    "stage": STAGE_DIR / "PCB_STAGE_FINAL.json",
    "a2_geometry": STAGE_A_DIR / "stage_a_geometry.json",
    "a2_verdict": STAGE_A_DIR / "verdict.json",
    "baseline": PLAN_DIR / "blue_return_baseline.json",
}


def sha(p):
    p = Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def is_sha(v):
    return isinstance(v, str) and re.fullmatch(r"[0-9a-f]{64}", v) is not None


def grounding_policy():
    return {
        "source": "用户明示 2026-12-23 15:18",
        "source_type": "DESIGN_TOPOLOGY_POLICY",
        "usable_as_excitation": False,
        "usable_as_material": False,
        "usable_as_model_assumption": True,
        "statement_1": "GND 不需要刻意使用过孔去连接；节点连线阶段可以不先考虑 GND 节点之间的连接。",
        "statement_2": "两层板顶层和底层铺铜都设为 GND，只需使用过孔连接两个铜片即可完成整个设备的 GND 布局。",
        "scope": "GND 网络的拓扑与直流连续性层面；与当前两层板 L1/L2 双面 GND 铺铜 + GND 缝合过孔结构一致。",
        "b_model_assumption": (
            "阶段 B 必须按当前实际结构建模：L1/L2 双面 GND 铺铜，GND 过孔承担两面铜片缝合，"
            "而非逐信号配置专用回流过孔；不得以「BLUE 旁边没有专用回流过孔」直接判定回流失效。"
        ),
        "does_not_prove": [
            "BLUE 高频返回电流的实际路径与回路面积",
            "换层处参考面切换的回流阻抗与电流密度",
            "对面层 GND 参考铜缺口 6.747318 mm 是否造成回流绕行",
            "EMC / SI 合规或可投板结论",
        ],
        "waives_nothing": [
            "A1 板厂能力版本原件 + attestation",
            "A3 有依据的激励 / 端口 / 边界数值",
            "阶段 B 两档网格收敛、原始数据、日志与 SHA",
            "阶段 C 责任方 DFM 与样机实测",
            "16 项契约全 closed 与 --require-ready 退出 0",
        ],
    }


def a3_slots():
    return [
        {"id": "A3-1", "name": "BLUE 激励波形 / 频率范围 / 上升沿", "unit": "V, Hz, s",
         "value": None, "source_status": "MISSING_SOURCED_VALUE", "source_citation": None,
         "required_from": "设计侧给出并标注来源（原理图 / BOM / MCU 配置）",
         "validation_rule": "freq_min_hz > 0, freq_max_hz >= freq_min_hz, rise_time_s > 0；必须附 source_citation",
         "b_dependencies": ["端口激励源", "两档网格场分布与电流密度"]},
        {"id": "A3-2", "name": "端口定义（源端 / 负载端 / 参考地）", "unit": "pad / net",
         "value": None, "source_status": "MISSING_SOURCED_VALUE", "source_citation": None,
         "required_from": "设计侧 + 原理图 / BOM 依据",
         "validation_rule": "须显式给出 source_pad=U2.30、load_pad=R8.1、reference_plane 并附来源",
         "b_dependencies": ["求解域端口边界", "回流阻抗提取"]},
        {"id": "A3-3", "name": "边界条件与求解域", "unit": "几何 / 边界类型",
         "value": None, "source_status": "MISSING_SOURCED_VALUE", "source_citation": None,
         "required_from": "求解责任人，须与 A2 近端窗口口径一致",
         "validation_rule": "须给出求解域边界（相对 200 mil 窗口）、吸收/开放边界与参考地边界并附来源",
         "b_dependencies": ["求解域网格", "场分布边界条件"]},
        {"id": "A3-4", "name": "求解器名称 / 版本、网格与收敛判据", "unit": "版本 / 容差",
         "value": None, "source_status": "NOT_EXECUTED", "source_citation": None,
         "required_from": "阶段 B，求解器固定版本后方可填入",
         "validation_rule": "须登记求解器名称/版本/许可/输入格式、两档网格参数与明示容差",
         "b_dependencies": ["两档网格收敛对照"]},
    ]


def build(root=ROOT):
    def rp(p):
        return Path(root) / Path(p).relative_to(ROOT)

    ev = {k: load(rp(v)) for k, v in INPUTS.items() if k != "pcb"}
    sha_map = {k: sha(rp(v)) for k, v in INPUTS.items()}
    a2 = ev["a2_geometry"]
    errs = []
    if sha_map["pcb"] != EXPECTED_PCB_SHA:
        errs.append("pcb_sha256 drift")
    if not a2.get("pcb_sha_consistent") or a2.get("pcb_sha256") != EXPECTED_PCB_SHA:
        errs.append("a2 geometry not bound to expected pcb_sha256")
    if ev["baseline"].get("pcb_sha256") != EXPECTED_PCB_SHA:
        errs.append("blue_return_baseline not bound to expected pcb_sha256")
    if (ev["a2_verdict"].get("inputs") or {}).get("pcb_sha256") != EXPECTED_PCB_SHA:
        errs.append("stage_a verdict not bound to expected pcb_sha256")

    slots = a3_slots()
    a3 = {
        "status": "SOURCES_REGISTERED_NO_VALUES_FILLED",
        "policy": "无依据的数值不填；只登记参数槽位、校验规则与可引用线索，不得以设计侧复算冒充来源值。",
        "filled_values": 0,
        "slots": slots,
        "source_registry": [
            {"id": "SR-1", "path": "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/PCB_STAGE_FINAL.json",
             "text": "无阻抗控制组，按 SWD ≤1 MHz / I²C 100 kHz 条件评估边沿与负载；实测与仿真未做。",
             "usable_as_blue_excitation": False,
             "why": "整板 SI 评估条件，非 BLUE 端口激励/频率范围定义"},
            {"id": "SR-2", "path": "用户明示 2026-12-23 15:18",
             "text": "GND 结构口径（双面 GND 铺铜 + 过孔缝合，节点连线阶段不刻意连 GND 节点）",
             "usable_as_blue_excitation": False, "usable_as_model_assumption": True},
            {"id": "SR-3", "path": "runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.json",
             "text": "A2 近端几何细化（5 段 / 2 过孔 / 200 mil 窗口 / 参考铜缺口）",
             "usable_as_geometry": True, "usable_as_material_or_excitation": False},
        ],
        "design_grounding_policy": grounding_policy(),
    }

    b = {
        "status": "NOT_EXECUTED",
        "results": [],
        "solver_contract": {
            "status": "NOT_SELECTED", "name": None, "version": None, "license": None,
            "input_format": None, "mesh_settings": {"coarse": None, "fine": None, "adaptive_refinement": None},
            "required_before_run": ["A1 板厂能力版本原件 + attestation",
                                    "A3-1..A3-3 有依据激励 / 端口 / 边界数值",
                                    "固定求解器版本与网格容差"],
        },
        "input_bindings": {
            "pcb_sha256": sha_map["pcb"],
            "a2_geometry_sha256": sha_map["a2_geometry"],
            "a2_verdict_sha256": sha_map["a2_verdict"],
            "baseline_sha256": sha_map["baseline"],
            "a1_stackup_materials": {"status": "BLOCKED_EXTERNAL_INPUT", "sha256": None},
            "a3_excitation_and_boundaries": {
                "status": a3["status"], "filled_values": 0, "sha256": None},
            "a2_extracted_anchors": {
                "blue_segments": a2["blue"]["segment_count"],
                "blue_vias": a2["blue"]["via_count"],
                "blue_total_length_mm": a2["blue"]["total_length_mm"],
                "near_radius_mil": a2["near_region"]["radius_mil"],
                "adjacent_vias_in_window": len(a2["adjacent_vias"]),
                "adjacent_ground_vias": sum(1 for v in a2["adjacent_vias"] if v.get("is_ground")),
                "nearest_ground_via_mil": min(
                    (v["distance_to_blue_copper_mil"] for v in a2["adjacent_vias"] if v.get("is_ground")),
                    default=None),
                "proven_return_via_for_blue": False,
                "reference_plane_total_gap_mm": a2["reference_plane_gaps"]["total_gap_length_mm"],
                "lowest_covered_ratio": min(
                    s["covered_ratio"] for s in a2["reference_plane_gaps"]["segments"]),
            },
        },
        "reference_plane_assumption": {
            "source": "用户明示 2026-12-23 15:18",
            "model": "L1/L2 双面 GND 铺铜，GND 过孔缝合两面铜片；非逐信号专用回流过孔模型",
            "a2_cross_check": "A2 缺口与覆盖比例是几何线索；是否影响回流由阶段 B 两档网格收敛判定",
        },
        "grid_convergence_plan": {
            "status": "NOT_EXECUTED", "minimum_levels": 2,
            "levels": [
                {"id": "coarse", "mesh_size": None, "adaptive_refinement": None, "cell_count": None},
                {"id": "fine", "mesh_size": None, "adaptive_refinement": None, "cell_count": None},
            ],
            "key_quantities": list(QUANTITIES),
            "tolerance": {q + "_pct": None for q in QUANTITIES},
            "rule": "两档网格各关键量相对差（除以较大值）均 <= 求解前明示容差；容差不得为 0 或负。",
        },
        "output_requirements": [
            "原始数据文件（非仅截图），逐档留 SHA-256",
            "求解器运行日志，逐档留 SHA-256",
            "求解器输入文件 SHA-256 与固定版本",
            "绑定 pcb_sha256、a2_geometry_sha256、a1_material_sha256、a3_excitation_sha256",
            "显式确认 grounding_policy_acknowledged=true（按双面 GND 铺铜 + 缝合过孔建模）",
        ],
        "cannot_prove": [
            "场分布 / 回流阻抗 / 电流密度数值（本骨架不含任何场量）",
            "实测波形、DFM 批准、EMC 认证或热实测",
            "可投板、可排名、分差或生产放行",
        ],
    }
    return {
        "schema": SCHEMA,
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "inputs_sha256": sha_map,
        "pcb_sha256": sha_map["pcb"],
        "pcb_sha_consistent": sha_map["pcb"] == EXPECTED_PCB_SHA
        and bool(a2.get("pcb_sha_consistent")) and not errs,
        "a3_excitation_and_boundaries": a3,
        "b_field_solve_skeleton": b,
        "boundaries": [
            "纯离线参数化骨架：不跑 EDA、不调用求解器、不输出任何场量数值、不测样机。",
            "A3 参数槽位 value 全 null、filled_values=0；用户 GND 口径仅作模型假设登记，不是激励或材料来源。",
            "A1 原件、A3 有依据数值、B 两档网格收敛、C 实测/DFM 均未解除；阶段 A/B/C 未关闭，不进 P1-3。",
            "不改变 V09 六类结论、契约 6/2/8、preflight.json、effective_uf、生产 HOLD；不排名、不算分差。",
        ],
        "errors": errs,
    }


def _finite_positive(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v > 0


def _safe_path(root, rel):
    if not isinstance(rel, str) or not rel or Path(rel).is_absolute():
        return None
    p = (Path(root) / rel).resolve()
    return p if p.is_relative_to(Path(root).resolve()) else None


def validate_solve_result(result, ctx, root=ROOT):
    """对未来的阶段 B 结果做严格机器门禁；当前骨架本身不产生任何结果。"""
    errors, checks = [], []

    def chk(name, cond, detail=""):
        checks.append({"id": name, "status": "PASS" if cond else "FAIL", "detail": detail})
        if not cond:
            errors.append(f"{name}: {detail}" if detail else name)

    ib = ctx.get("b_field_solve_skeleton", ctx)["input_bindings"]
    chk("schema", result.get("schema") == RESULT_SCHEMA, "result schema mismatch")
    chk("pcb_sha_bound", result.get("pcb_sha256") == EXPECTED_PCB_SHA, "must bind current PCB")
    chk("a2_geometry_sha_bound",
        result.get("a2_geometry_sha256") == ib["a2_geometry_sha256"],
        "must bind A2 geometry SHA")
    chk("a1_material_closed",
        ib["a1_stackup_materials"]["status"] != "BLOCKED_EXTERNAL_INPUT"
        and is_sha(result.get("a1_material_sha256")),
        "A1 board-fab capability original not attested")
    chk("a3_values_sourced",
        ib["a3_excitation_and_boundaries"]["filled_values"] >= 3
        and is_sha(result.get("a3_excitation_sha256")),
        "A3-1..A3-3 must have sourced values")

    solver = result.get("solver") or {}
    chk("solver_fixed",
        all(isinstance(solver.get(k), str) and solver[k].strip() for k in ("name", "version", "license", "input_format")),
        "solver name/version/license/input_format required")
    ms = solver.get("mesh_settings") or {}
    chk("mesh_settings_fixed", bool(ms.get("coarse")) and bool(ms.get("fine")),
        "coarse and fine mesh settings required")

    levels = result.get("levels") or []
    chk("two_distinct_levels",
        isinstance(levels, list) and len(levels) >= 2
        and len({lv.get("id") for lv in levels}) >= 2,
        "at least two distinct mesh levels required")
    if isinstance(levels, list):
        for lv in levels[:2]:
            tag = lv.get("id") or "?"
            raw = _safe_path(root, lv.get("raw_data_path"))
            log = _safe_path(root, lv.get("log_path"))
            chk(f"raw_data_{tag}", raw is not None and raw.is_file(), "raw data file missing or unsafe path")
            chk(f"raw_sha_{tag}", raw is not None and raw.is_file()
                and sha(raw) == lv.get("result_sha256"), "result_sha256 mismatch")
            chk(f"log_{tag}", log is not None and log.is_file(), "solver log missing or unsafe path")
            chk(f"input_sha_{tag}", is_sha(lv.get("input_sha256")), "input_sha256 missing")
            q = lv.get("key_quantities") or {}
            for name in QUANTITIES:
                chk(f"quantity_{tag}_{name}", _finite_positive(q.get(name)), "positive finite value required")

    tol = result.get("tolerance") or {}
    chk("tolerance_explicit",
        all(_finite_positive(tol.get(q + "_pct")) for q in QUANTITIES),
        "positive explicit tolerance required for every key quantity")
    if (len(levels) >= 2 and isinstance(levels[0].get("key_quantities"), dict)
            and isinstance(levels[1].get("key_quantities"), dict)
            and all(_finite_positive(tol.get(q + "_pct")) for q in QUANTITIES)):
        a, b = levels[0]["key_quantities"], levels[1]["key_quantities"]
        for q in QUANTITIES:
            va, vb = a.get(q), b.get(q)
            ok = _finite_positive(va) and _finite_positive(vb) and (
                abs(va - vb) / max(abs(va), abs(vb)) * 100 <= tol[q + "_pct"])
            chk(f"converged_{q}", ok, "two-level delta exceeds tolerance")

    chk("grounding_policy_acknowledged", result.get("grounding_policy_acknowledged") is True,
        "must acknowledge dual-GND-pour + stitching-via model assumption")
    chk("no_unbacked_return_claim",
        not (result.get("proven_return_for_blue") is True and result.get("field_solve_executed") is not True),
        "cannot claim proven return without executed field solve")
    return {"ok": not errors, "errors": errors, "checks": checks}


def _ok_result(root, tag="ok"):
    """仅在临时目录造校验器正例；绝不写入真实证据目录。"""
    d = Path(root) / tag
    d.mkdir(parents=True, exist_ok=True)
    levels = []
    for i, (lid, imp, jdens, plen) in enumerate((
            ("coarse", 0.125, 4.2e5, 16.8), ("fine", 0.122, 4.31e5, 16.6))):
        raw = d / f"{lid}_field.dat"
        log = d / f"{lid}_solver.log"
        raw.write_text(f"SYNTHETIC VALIDATOR SELF-TEST ONLY {lid}\n", encoding="utf-8")
        log.write_text(f"SYNTHETIC VALIDATOR SELF-TEST ONLY log {lid}\n", encoding="utf-8")
        levels.append({
            "id": lid, "raw_data_path": raw.relative_to(root).as_posix(),
            "log_path": log.relative_to(root).as_posix(),
            "result_sha256": sha(raw), "input_sha256": "a" * 64,
            "key_quantities": {"return_impedance_ohm": imp,
                               "peak_current_density_A_per_m2": jdens,
                               "return_path_length_mm": plen},
        })
    return {
        "schema": RESULT_SCHEMA, "pcb_sha256": EXPECTED_PCB_SHA,
        "a2_geometry_sha256": sha(INPUTS["a2_geometry"]),
        "a1_material_sha256": "b" * 64, "a3_excitation_sha256": "c" * 64,
        "solver": {"name": "SELF_TEST_ONLY", "version": "0", "license": "synthetic",
                   "input_format": "synthetic", "mesh_settings": {"coarse": "0.125mm", "fine": "0.0625mm"}},
        "levels": levels,
        "tolerance": {q + "_pct": 10.0 for q in QUANTITIES},
        "grounding_policy_acknowledged": True,
        "field_solve_executed": True,
        "proven_return_for_blue": False,
    }


def self_test():
    ctx = build()
    cases = []

    def add(name, cond, detail=""):
        cases.append({"id": name, "status": "PASS" if cond else "FAIL", "detail": detail})

    add("a3_all_values_null", ctx["a3_excitation_and_boundaries"]["filled_values"] == 0
        and all(s["value"] is None for s in ctx["a3_excitation_and_boundaries"]["slots"]))
    gp = ctx["a3_excitation_and_boundaries"]["design_grounding_policy"]
    add("grounding_policy_registered",
        "刻意使用过孔去连接" in gp["statement_1"]
        and "不先考虑 GND 节点之间的连接" in gp["statement_1"]
        and "顶层和底层铺铜都设为 GND" in gp["statement_2"]
        and gp["usable_as_model_assumption"] is True and gp["usable_as_excitation"] is False)
    add("grounding_policy_waives_nothing", len(gp["does_not_prove"]) >= 4 and len(gp["waives_nothing"]) >= 5)
    add("b_not_executed", ctx["b_field_solve_skeleton"]["status"] == "NOT_EXECUTED"
        and ctx["b_field_solve_skeleton"]["results"] == []
        and all(t is None for t in ctx["b_field_solve_skeleton"]["grid_convergence_plan"]["tolerance"].values()))
    add("bindings_consistent", ctx["pcb_sha_consistent"] and not ctx["errors"])
    add("a2_anchors_bound",
        ctx["b_field_solve_skeleton"]["input_bindings"]["a2_extracted_anchors"]["blue_total_length_mm"] == 14.142438
        and ctx["b_field_solve_skeleton"]["input_bindings"]["a2_extracted_anchors"]["reference_plane_total_gap_mm"] == 6.747318)

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        ok = _ok_result(root)
        add("validator_rejects_unclosed_inputs", not validate_solve_result(ok, ctx, root)["ok"],
            ",".join(e.split(":")[0] for e in validate_solve_result(ok, ctx, root)["errors"]))
        closed = copy.deepcopy(ctx)  # A1/A3 关闭状态仅在临时 ctx 模拟，用于校验器正/负例
        closed["b_field_solve_skeleton"]["input_bindings"]["a1_stackup_materials"]["status"] = "CLOSED_ATTESTED"
        closed["b_field_solve_skeleton"]["input_bindings"]["a3_excitation_and_boundaries"]["filled_values"] = 3
        add("validator_accepts_when_inputs_closed", validate_solve_result(ok, closed, root)["ok"],
            str(validate_solve_result(ok, closed, root)["errors"]))

        neg = []

        def neg_case(name, mutate):
            r = copy.deepcopy(ok)
            mutate(r)
            rep = validate_solve_result(r, closed, root)
            neg.append({"id": name, "status": "PASS" if not rep["ok"] else "FAIL",
                        "rejected_by": [e.split(":")[0] for e in rep["errors"]][:4]})

        neg_case("tamper_pcb_sha", lambda r: r.update(pcb_sha256="0" * 64))
        neg_case("tamper_a2_sha", lambda r: r.update(a2_geometry_sha256="0" * 64))
        neg_case("a1_not_closed", lambda r: r.update(a1_material_sha256=None))
        neg_case("a3_not_sourced", lambda r: r.update(a3_excitation_sha256=None))
        neg_case("single_mesh_level", lambda r: r.update(levels=r["levels"][:1]))
        neg_case("missing_raw_data", lambda r: r["levels"][1].update(raw_data_path="synthetic/missing.dat"))
        neg_case("missing_solver_log", lambda r: r["levels"][1].update(log_path="synthetic/missing.log"))
        neg_case("result_sha_mismatch", lambda r: r["levels"][1].update(result_sha256="0" * 64))
        neg_case("unsafe_absolute_path", lambda r: r["levels"][0].update(raw_data_path=str(root / "ok/coarse_field.dat")))
        neg_case("exceeds_convergence_tolerance",
                 lambda r: r["levels"][1]["key_quantities"].update(return_impedance_ohm=0.5))
        neg_case("zero_tolerance", lambda r: r["tolerance"].update(return_impedance_ohm_pct=0))
        neg_case("grounding_policy_not_acknowledged", lambda r: r.update(grounding_policy_acknowledged=False))
        neg_case("unbacked_return_claim",
                 lambda r: r.update(proven_return_for_blue=True, field_solve_executed=False))
        for n in neg:
            add("reject_" + n["id"], n["status"] == "PASS", ",".join(n["rejected_by"]))
    return {"schema": "p1-2-skeleton-probes-v1",
            "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "verdict": "PASS" if all(c["status"] == "PASS" for c in cases) else "FAIL",
            "passed": sum(1 for c in cases if c["status"] == "PASS"),
            "total": len(cases),
            "scope": "隔离临时目录合成校验器正/负例，真实证据与候选 26 PCB 只读；不产生任何场求解数值",
            "cases": cases}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--out", default=str(HERE / "a3_b_skeleton.json"))
    args = ap.parse_args()
    if args.self_test:
        rep = self_test()
        (HERE / "skeleton_probes.json").write_text(
            json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"skeleton probes: {rep['verdict']} {rep['passed']}/{rep['total']}")
        return 0 if rep["verdict"] == "PASS" else 1
    out = build()
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"a3_b_skeleton: filled_values={out['a3_excitation_and_boundaries']['filled_values']} "
          f"b_status={out['b_field_solve_skeleton']['status']} errors={len(out['errors'])}")
    return 0 if not out["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
