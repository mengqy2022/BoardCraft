#!/usr/bin/env python3
"""P1-2 阶段 C 离线前置：实测 / DFM 计划框架 + 未来成果验收器 + 自测探针。

严格边界（不可突破）：
- 本脚本只产出计划条目、测量点定义（锚定 A2 实测坐标）、责任方作业单模板与验收契约；
- 所有 measured_value / conclusion 一律 null，status=PLANNING_ONLY_NOT_EXECUTED；
- 不填 A1 层叠/Dk/Df/铜厚、不填 A3 激励/端口/边界数值、不写 A3-4 求解器版本；
- 不调用 EDA / ElmerSolver / 任何仪表，不产生 DFM 报告、实测波形、EMC/热数据；
- 不替代 inbox 5 槽责任方原件与 attestation，不改写契约 / preflight.json / PCB。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE.parent
ROOT = RUNS.parent.parent

A2_GEOMETRY = RUNS / "20261223-0920-p1-2-stage-a" / "stage_a_geometry.json"
A2_VERDICT = RUNS / "20261223-0920-p1-2-stage-a" / "verdict.json"
SKELETON = RUNS / "20261223-1518-p1-2-a3-b-skeleton" / "a3_b_skeleton.json"
MESH_MANIFEST = RUNS / "20261223-1625-p1-2-mesh-inputs" / "mesh_inputs_manifest.json"
PLAN = RUNS / "20261222-2350-p1-2-plan" / "PLAN.md"
PCB = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/pcb/PCB1.epcb2"
STAGE_FINAL = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/PCB_STAGE_FINAL.json"
PREFLIGHT = ROOT / "contest/BoardCraft/examples/F_Pulse_R2/evidence/preflight.json"
CLOSURE = RUNS / "20261222-2218-p1-1-preflight-closure/preflight_closure.json"
BATCH1_MANIFEST = RUNS / "20261222-2240-batch1-external-inputs/batch1_inputs_manifest.json"
BATCH23_MANIFEST = RUNS / "20261222-2340-batch23-inputs/batch23_inputs_manifest.json"

EXPECTED_PCB_SHA = "0343af426f904608dfe89237bf2e5e55cf64f45fbb28be10b7ca43bf26b0cf26"
EXPECTED_A2_SHA = "5e36f70bc666de8ed3e1ccfe5adc89310d4c20c9bc7d54ad3323dc0d770b90d9"
PLAN_SCHEMA = "p1-2-stage-c-plan-v1"
RESULT_SCHEMA = "p1-2-stage-c-result-v1"

INPUTS = {
    "pcb": PCB,
    "stage_final": STAGE_FINAL,
    "a2_geometry": A2_GEOMETRY,
    "a2_verdict": A2_VERDICT,
    "skeleton": SKELETON,
    "mesh_manifest": MESH_MANIFEST,
    "plan_md": PLAN,
    "preflight": PREFLIGHT,
    "closure": CLOSURE,
    "batch1_manifest": BATCH1_MANIFEST,
    "batch23_manifest": BATCH23_MANIFEST,
}

PLACEHOLDER = re.compile(r"<填[^>]*>|<[^>]*签名[^>]*>|<[^>]*file[^>]*>")
FORBIDDEN_MEASUREMENT_SOURCES = {
    "field_solve", "design_recheck", "datasheet_interpolation",
    "estimate", "ocr", "public_datasheet_page", "schematic_simulation",
}


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


class PlanError(Exception):
    pass


def validate_inputs(inputs: dict | None = None) -> dict:
    """校验全部输入绑定；任一漂移或口径缺失即拒绝构建计划。inputs 可注入隔离副本用于负例。"""
    src = dict(INPUTS if inputs is None else inputs)
    sha_map = {k: sha(v) for k, v in src.items()}
    if sha_map["pcb"] != EXPECTED_PCB_SHA:
        raise PlanError("PCB sha256 drifted from 0343af42...")
    a2 = load(src["a2_geometry"])
    if a2.get("pcb_sha256") != EXPECTED_PCB_SHA or a2.get("pcb_sha_consistent") is not True:
        raise PlanError("A2 geometry not bound to expected PCB")
    if sha_map["a2_geometry"] != EXPECTED_A2_SHA:
        raise PlanError("A2 geometry sha256 drifted from 5e36f70b...")
    av = load(src["a2_verdict"])
    if av.get("inputs", {}).get("pcb_sha256") != EXPECTED_PCB_SHA:
        raise PlanError("A2 verdict not bound to expected PCB")
    mm = load(src["mesh_manifest"])
    if mm.get("input_bindings", {}).get("pcb_sha256") != EXPECTED_PCB_SHA:
        raise PlanError("mesh manifest not bound to expected PCB")
    if mm.get("input_bindings", {}).get("a2_geometry_sha256") != EXPECTED_A2_SHA:
        raise PlanError("mesh manifest not bound to expected A2 geometry")
    sk = load(src["skeleton"])
    gp = sk.get("a3_excitation_and_boundaries", {}).get("design_grounding_policy", {})
    if ("GND 不需要刻意使用过孔去连接" not in gp.get("statement_1", "")
            or "顶层和底层铺铜都设为 GND" not in gp.get("statement_2", "")
            or gp.get("usable_as_model_assumption") is not True
            or gp.get("usable_as_excitation") is not False):
        raise PlanError("grounding policy not registered as model assumption only")
    a3 = sk.get("a3_excitation_and_boundaries", {})
    if a3.get("filled_values") != 0 or any(s.get("value") is not None for s in a3.get("slots", [])):
        raise PlanError("A3 excitation must remain unfilled before planning")
    pf = load(src["preflight"])
    for key in ("production_release", "hardware_tested"):
        if pf.get(key) is not False:
            raise PlanError(f"preflight {key} must stay false")
    for cap in pf.get("capacitors", []):
        if cap.get("effective_uf") is not None:
            raise PlanError("preflight effective_uf must stay null")
    return {"sha256": sha_map, "a2": a2, "skeleton": sk, "mesh_manifest": mm,
            "preflight": pf, "a2_verdict": av}


def anchors_from_a2(a2: dict) -> dict:
    """测量点锚点全部取自 A2 实测几何，不臆造任何坐标。"""
    blue = a2["blue"]
    gnd = [v for v in a2["adjacent_vias"] if v.get("is_ground")]
    gaps = a2["reference_plane_gaps"]
    return {
        "source": "20261223-0920-p1-2-stage-a/stage_a_geometry.json",
        "pcb_sha256": a2["pcb_sha256"],
        "near_region": a2["near_region"],
        "blue_segments": blue["segments"],
        "blue_vias": blue["vias"],
        "gnd_stitch_vias": gnd,
        "reference_plane_gap": {
            "total_gap_length_mm": gaps["total_gap_length_mm"],
            "total_gap_length_mil": gaps["total_gap_length_mil"],
            "min_covered_ratio": min(s["covered_ratio"] for s in gaps["segments"]),
            "scope": gaps["scope"],
        },
        "proven_return_for_blue": False,
    }


def measurement_points(a2: dict) -> list:
    """BLUE 实测测量点：位置锚定 A2，采样/带宽/触发条件待 A3 冻结，故全 null。"""
    blue = a2["blue"]
    segs = blue["segments"]
    vias = blue["vias"]
    gnd = sorted([v for v in a2["adjacent_vias"] if v.get("is_ground")],
                 key=lambda v: v["distance_to_blue_copper_mil"])
    gaps = a2["reference_plane_gaps"]
    min_gap = min(gaps["segments"], key=lambda s: s["covered_ratio"])
    return [
        {
            "id": "MP-01", "name": "U2.30 源端 BLUE 对 GND 时域波形",
            "anchor": {"kind": "blue_segment_start", "coordinate_mil": segs[0]["start"],
                       "layer_id": segs[0]["layerId"], "segment_id": segs[0]["id"]},
            "quantity": "上升沿 / 过冲 / 振铃 / 高电平",
            "method": "示波器 + 高阻低电容有源探头，地弹簧就近接地；禁止长地线",
            "instrument_settings": {"model": None, "bandwidth_hz": None, "sample_rate_hz": None,
                                    "probe_model": None, "probe_capacitance_pf": None,
                                    "trigger": None, "ambient": None},
            "measured_value": None, "raw_data_files": [], "status": "PLANNING_ONLY",
        },
        {
            "id": "MP-02", "name": "R8.1 负载端 BLUE 对 GND 时域波形",
            "anchor": {"kind": "blue_segment_end", "coordinate_mil": segs[-1]["end"],
                       "layer_id": segs[-1]["layerId"], "segment_id": segs[-1]["id"]},
            "quantity": "与 MP-01 配对的传输延迟 / 振铃差 / 反射",
            "method": "同 MP-01 同次同步采集；两探头等长等型号，通道延迟已校准",
            "instrument_settings": {"model": None, "bandwidth_hz": None, "sample_rate_hz": None,
                                    "probe_model": None, "probe_capacitance_pf": None,
                                    "trigger": None, "ambient": None},
            "measured_value": None, "raw_data_files": [], "status": "PLANNING_ONLY",
        },
        {
            "id": "MP-03", "name": "BLUE 换层过孔 V1 近端磁场扫描",
            "anchor": {"kind": "blue_via", "coordinate_mil": vias[0]["center"],
                       "via_id": vias[0]["id"], "hole_mil": vias[0]["holeDiameter_mil"],
                       "pad_mil": vias[0]["viaDiameter_mil"]},
            "quantity": "换层处近场相对幅值分布与最近 GND 缝合过孔（%s, %s mil）电流转移线索"
                        % (gnd[0]["center"], gnd[0]["distance_to_blue_copper_mil"]),
            "method": "近场 H 探头 + 频谱仪/示波器扫掠，固定探头高度与步进；不剖板、不割铜",
            "instrument_settings": {"model": None, "bandwidth_hz": None, "rbw_hz": None,
                                    "probe_model": None, "probe_height_mm": None,
                                    "step_mm": None, "trigger": None, "ambient": None},
            "measured_value": None, "raw_data_files": [], "status": "PLANNING_ONLY",
        },
        {
            "id": "MP-04", "name": "BLUE 换层过孔 V2 近端磁场扫描",
            "anchor": {"kind": "blue_via", "coordinate_mil": vias[1]["center"],
                       "via_id": vias[1]["id"], "hole_mil": vias[1]["holeDiameter_mil"],
                       "pad_mil": vias[1]["viaDiameter_mil"]},
            "quantity": "第二换层处近场相对幅值分布与参考面切换线索",
            "method": "同 MP-03；与 MP-03 使用同一探头高度、步进与扫掠参数以便可比",
            "instrument_settings": {"model": None, "bandwidth_hz": None, "rbw_hz": None,
                                    "probe_model": None, "probe_height_mm": None,
                                    "step_mm": None, "trigger": None, "ambient": None},
            "measured_value": None, "raw_data_files": [], "status": "PLANNING_ONLY",
        },
        {
            "id": "MP-05", "name": "对面参考铜最低覆盖段近场扫描",
            "anchor": {"kind": "reference_plane_gap_segment", "segment_id": min_gap["blue_segment"],
                       "signal_layer": min_gap["signal_layer"],
                       "reference_layer": min_gap["reference_layer"],
                       "covered_ratio": min_gap["covered_ratio"],
                       "gap_length_mm": min_gap["gap_length_mm"]},
            "quantity": "参考铜缺口附近场强热点与回流绕行线索",
            "method": "近场 H/E 探头定点与线性扫掠；与 MP-03/04 同设置对照",
            "instrument_settings": {"model": None, "bandwidth_hz": None, "rbw_hz": None,
                                    "probe_model": None, "probe_height_mm": None,
                                    "step_mm": None, "trigger": None, "ambient": None},
            "measured_value": None, "raw_data_files": [], "status": "PLANNING_ONLY",
        },
        {
            "id": "MP-06", "name": "3V3 电源轨纹波对照（排除电源耦合误判）",
            "anchor": {"kind": "control_variable", "scope": "U2.30 BLUE Toggle 同步 3V3 Rail",
                       "related_evidence": "L3 / C1d 样机实测作业单"},
            "quantity": "BLUE 翻转同步的 3V3 纹波，作为控制变量",
            "method": "示波器 AC 耦合 + 短地弹簧，与 MP-01 同步触发",
            "instrument_settings": {"model": None, "bandwidth_hz": None, "sample_rate_hz": None,
                                    "probe_model": None, "trigger": None, "ambient": None},
            "measured_value": None, "raw_data_files": [], "status": "PLANNING_ONLY",
        },
    ]


def build() -> dict:
    ctx = validate_inputs()
    a2 = ctx["a2"]
    sk = ctx["skeleton"]
    sha_map = ctx["sha256"]
    anchors = anchors_from_a2(a2)
    points = measurement_points(a2)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return {
        "schema": PLAN_SCHEMA,
        "utc": now,
        "status": "PLANNING_ONLY_NOT_EXECUTED",
        "scope": "P1-2 阶段 C 实测 / DFM / EMC-热计划框架；只定义条目、测点、责任方作业单与验收契约，不产出实测或 DFM 结论",
        "input_bindings": {"pcb_sha256": EXPECTED_PCB_SHA,
                           "a2_geometry_sha256": EXPECTED_A2_SHA,
                           "files_sha256": sha_map},
        "plan_baseline": {
            "source": "runs/P0-Pulse-R2-BLUE/20261222-2350-p1-2-plan/PLAN.md#阶段-C",
            "stage_a": "A2 DONE_REPLAYABLE；A1 BLOCKED_EXTERNAL_INPUT；A3 SOURCES_REGISTERED_NO_VALUES_FILLED(filled_values=0)",
            "stage_b": "NOT_EXECUTED；已具备两档网格输入与空 .sif 模板，无场量结果",
            "stage_a_b_c_all_closed": False,
        },
        "grounding_policy": {
            "source": "用户明示 2026-12-23 15:18（登记于 a3_b_skeleton.json）",
            "statement_1": sk["a3_excitation_and_boundaries"]["design_grounding_policy"]["statement_1"],
            "statement_2": sk["a3_excitation_and_boundaries"]["design_grounding_policy"]["statement_2"],
            "usable_as_model_assumption": True,
            "usable_as_excitation": False,
            "implication_for_stage_c": "L1/L2 双面 GND 铺铜 + 缝合过孔为结构口径；实测须检验实际回流与近场，不得因无 BLUE 专用回流过孔预判失效，也不得以结构口径豁免实测",
        },
        "a2_anchors": anchors,
        "measurement_point_protocol": {
            "sampling_and_trigger_source": "A3 激励/边界有来源数值冻结后填写；当前全 null，不预设频率/上升沿/带宽",
            "control_variable_required": True,
            "raw_data_required": True,
            "screenshot_alone_insufficient": True,
        },
        "c_items": [
            {
                "id": "C1_fab_assembly_dfm",
                "title": "板厂 / 装配厂：能力版本、DFM 报告、钢网与贴装文件",
                "owner": "PCB 板厂 + 贴片厂/钢网厂（责任方签署）",
                "target_type": "assembly_document",
                "status": "PLANNING_ONLY_NOT_EXECUTED",
                "dfm_report_sha256": None,
                "conclusion": None,
                "required_originals": [
                    {"item": "板厂能力版本（层叠、Dk/Df、铜厚、阻焊、槽孔与外形公差、生效日期）",
                     "cross_check": "preflight 输入② + inbox/U2 + 阶段 A1（共用同一份能力版本）"},
                    {"item": "板厂 DFM 报告（含 0.50 mm 钻刀 / 0.70 mm 刀程 NPTH 槽、镀后成品槽宽、铜到边与阻焊桥）",
                     "cross_check": "preflight 输入② + U2 判据"},
                    {"item": "钢网开口图（LED1 六垫及 USB1/SW1/SW2，含开口尺寸、比例、钢网厚度）",
                     "cross_check": "preflight 输入③ + inbox/3 + L2 判据；cam.json 无钢网层"},
                    {"item": "1:1 贴装图与首件极性照片（LED1 公共阴极、USB1 焊端重叠、SW 触点方向）",
                     "cross_check": "preflight 输入③ + inbox/3 + inbox/4 + L2/U4b/S2"},
                ],
                "common_manufacturing_conditions": {
                    "confirmed_by_board_fab": None,
                    "confirmed_by_assembly_fab": None,
                    "shared_capability_version_sha256": None,
                    "status": "PENDING_EXTERNAL_CONFIRMATION",
                },
                "prohibited_substitutes": ["公开工艺能力网页", "cam.json 设计复算", "设计侧自评 DFM", "场求解结果"],
                "request_template": "requests/C1_fab_assembly_dfm.md",
            },
            {
                "id": "C2_prototype_measurement",
                "title": "样机实测：BLUE 时域/频域波形、回流近场扫描与控制变量",
                "owner": "样机实测（责任方签署）",
                "target_type": "measurement",
                "status": "PLANNING_ONLY_NOT_EXECUTED",
                "measurement_points": points,
                "excitation_conditions": {
                    "source": "A3 有来源数值（当前 filled_values=0，不得预设）",
                    "waveform_frequency_rise_time": None,
                    "port_definition": None,
                    "boundary_and_domain": None,
                },
                "cross_check_inbox": ["inbox/5（L3 / C1c / C1d）", "inbox/4（U3 / U4b / S2 结构实测）"],
                "required_deliverables": [
                    "每个测点的原始采样数据（CSV/TDMS/二进制原始格式，非仅截图）",
                    "仪表/探头/带宽/采样率/触发/环境与校准记录",
                    "测量点相对 A2 坐标的标定照片与位置说明",
                    "签署 attestation（original_file / signer / date / original_sha256）",
                ],
                "prohibited_substitutes": ["Elmer 场求解结果", "A2 几何覆盖比例", "电源脚去耦回路直流网格复算", "数据手册估算", "unproven_return_for_blue=true 声明"],
                "request_template": "requests/C2_prototype_measurement.md",
            },
            {
                "id": "C3_emc_thermal",
                "title": "EMC 认证与热实测计划（冻结后执行）",
                "owner": "EMC / 热责任方（责任方签署）",
                "target_type": "certification_plan",
                "status": "PLANNING_ONLY_NOT_EXECUTED",
                "execution_allowed": False,
                "prerequisites": {
                    "a1_originals_closed": False,
                    "a3_sourced_values_closed": False,
                    "b_two_mesh_converged": False,
                    "c1_common_manufacturing_conditions_frozen": False,
                    "c2_prototype_measurements_closed": False,
                },
                "plan_items": [
                    {"item": "EMC 预扫描与认证范围/标准/场地计划", "measured_value": None, "status": "NOT_EXECUTED"},
                    {"item": "热实测点、热电偶布置、环境箱与稳态判据计划", "measured_value": None, "status": "NOT_EXECUTED"},
                ],
                "prohibited_substitutes": ["热仿真估算写成实测", "近场扫描写成认证通过", "未冻结设计/制造条件下出结论"],
                "request_template": "requests/C3_emc_thermal_plan.md",
            },
        ],
        "inbox_crosswalk": [
            {"slot": "U1", "p1_1_criterion": "U1", "stage_c_ref": "C1 DFM 对照基准（连接器配合尺寸）", "role": "只读交叉，不重复收集"},
            {"slot": "U2", "p1_1_criterion": "U2", "stage_c_ref": "C1 板厂能力版本 / DFM 输入", "role": "共用同一份板厂能力版本"},
            {"slot": "3", "p1_1_criterion": "L2", "stage_c_ref": "C1 钢网开口与贴装文件", "role": "共用同一份贴片厂原件"},
            {"slot": "4", "p1_1_criterion": "U3/U4b/S2", "stage_c_ref": "C1 1:1 贴装与 C2 结构对照", "role": "只读交叉"},
            {"slot": "5", "p1_1_criterion": "L3/C1c/C1d", "stage_c_ref": "C2 样机实测交叉", "role": "不得重复计数或互相替代"},
        ],
        "result_validation_contract": {
            "schema": RESULT_SCHEMA,
            "required_fields": ["schema", "pcb_sha256", "plan_sha256", "item_id", "owner",
                                "original_file", "original_sha256", "attestation",
                                "no_simulation_as_measurement", "raw_data_files"],
            "attestation_fields": ["original_file", "signer", "date", "original_sha256"],
            "forbidden_measurement_sources": sorted(FORBIDDEN_MEASUREMENT_SOURCES),
            "c3_requires_all_prerequisites_frozen": True,
            "note": "未来成果包必须过 validate_stage_c_result 才可进入阶段 C 关闭讨论；不自动关闭契约或生产 HOLD",
        },
        "boundaries": {
            "measured_values_filled": 0,
            "dfm_report_present": False,
            "prototype_measurement_present": False,
            "emc_thermal_executed": False,
            "request_templates_are_originals": False,
            "request_templates_are_attestations": False,
            "contract_or_preflight_modified": False,
            "cannot_prove": [
                "BLUE 回流路径已证实或已证伪",
                "可制造性 / DFM 批准",
                "样机电气或 EMC/热实测结论",
                "16 项契约关闭 / --require-ready 退出 0 / 分差与排名",
            ],
        },
    }


def validate_stage_c_result(result: dict, plan: dict, root: Path) -> dict:
    """未来阶段 C 成果包验收器：结构与来源严格校验；不产生结论、不自动关闭门禁。"""
    errors = []

    def chk(cond, msg):
        if not cond:
            errors.append(msg)

    chk(isinstance(result, dict), "result must be an object")
    if not isinstance(result, dict):
        return {"ok": False, "errors": errors}
    chk(result.get("schema") == RESULT_SCHEMA, "result schema mismatch")
    chk(result.get("pcb_sha256") == EXPECTED_PCB_SHA, "pcb_sha256 not bound to 0343af42...")
    chk(result.get("plan_sha256") == sha(HERE / "stage_c_plan.json"), "plan_sha256 not bound to current plan")
    chk(result.get("item_id") in {c["id"] for c in plan["c_items"]}, "unknown item_id")
    chk(result.get("no_simulation_as_measurement") is True, "must explicitly forbid simulation-as-measurement")
    chk(result.get("owner") and not PLACEHOLDER.search(str(result["owner"])), "owner missing or placeholder")

    att = result.get("attestation")
    chk(isinstance(att, dict), "attestation missing")
    if isinstance(att, dict):
        for f in ("original_file", "signer", "date", "original_sha256"):
            v = att.get(f)
            chk(isinstance(v, str) and v.strip() and not PLACEHOLDER.search(v), f"attestation.{f} missing or placeholder")
        chk(bool(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", str(att.get("date", "")))),
            "attestation.date must be YYYY-MM-DD")
        chk(bool(re.fullmatch(r"[0-9a-f]{64}", str(att.get("original_sha256", "")))),
            "attestation.original_sha256 must be 64 lowercase hex")

    rel = result.get("original_file")
    chk(isinstance(rel, str) and rel and not Path(rel).is_absolute() and ".." not in Path(rel).parts,
        "original_file must be a safe relative path")
    if isinstance(rel, str) and rel and not Path(rel).is_absolute() and ".." not in Path(rel).parts:
        orig = root / rel
        chk(orig.is_file(), "original_file does not exist")
        if orig.is_file():
            chk(sha(orig) == result.get("original_sha256"), "original_sha256 mismatch")
            chk(sha(orig) == att.get("original_sha256"), "attestation.original_sha256 mismatch")
        chk(not rel.startswith("runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/requests/"),
            "request template cannot be used as signed original")

    raw = result.get("raw_data_files")
    chk(isinstance(raw, list) and len(raw) > 0, "raw_data_files missing or empty")
    if isinstance(raw, list):
        for item in raw:
            chk(isinstance(item, dict) and isinstance(item.get("path"), str)
                and not Path(item["path"]).is_absolute() and ".." not in Path(item["path"]).parts,
                "raw data entry must have safe relative path")
            chk(isinstance(item, dict) and bool(re.fullmatch(r"[0-9a-f]{64}", str(item.get("sha256", "")))),
                "raw data entry must carry sha256")
            if isinstance(item, dict) and isinstance(item.get("path"), str):
                p = root / item["path"]
                chk(p.is_file() and sha(p) == item.get("sha256"), "raw data file missing or sha mismatch")

    src = result.get("source_of_truth")
    chk(src not in FORBIDDEN_MEASUREMENT_SOURCES, "forbidden measurement source_of_truth")

    inst = result.get("instrument_settings")
    chk(isinstance(inst, dict) and inst.get("model") and not PLACEHOLDER.search(str(inst.get("model"))),
        "instrument_settings.model missing or placeholder")

    if result.get("item_id") == "C3_emc_thermal":
        pre = result.get("prerequisites_frozen")
        chk(isinstance(pre, dict) and all(pre.get(k) is True for k in plan["c_items"][2]["prerequisites"]),
            "C3 prerequisites not all frozen")

    return {"ok": not errors, "errors": errors}


def make_request_templates() -> dict:
    """生成三份空作业单模板（显式标注不是原件、不是 attestation）。"""
    text = {
        "requests/C1_fab_assembly_dfm.md": """# 阶段 C-1 作业单模板：板厂 / 装配厂 DFM 与能力版本

> **TEMPLATE_NOT_ORIGINAL_NOT_ATTESTATION**：本文件是空白请求模板，**不是**责任方原件、DFM 报告或签署 attestation；不得计入契约证据或 attestation 槽位。

**致**：PCB 板厂 + 贴片厂 / 钢网厂（责任方签署）
**绑定 PCB SHA-256**：`0343af426f904608dfe89237bf2e5e55cf64f45fbb28be10b7ca43bf26b0cf26`

## 一、请交付原件（每项注明版本号 / 生效日期 / 签署方）
1. 板厂能力版本：层叠、Dk/Df、铜厚、阻焊、槽孔与外形公差（与 preflight 输入②、inbox/U2、阶段 A1 共用同一份版本）。
2. 板厂 DFM 报告：0.50 mm 钻刀 / 0.70 mm 刀程 NPTH 槽、镀后成品槽宽、铜到边与阻焊桥。
3. 钢网开口图：LED1 六垫及 USB1/SW1/SW2，含开口尺寸、比例、钢网厚度（与 preflight 输入③、inbox/3 交叉）。
4. 1:1 贴装图与首件极性照片：LED1 公共阴极、USB1 焊端重叠、SW 触点方向（与 inbox/3、inbox/4 交叉）。

## 二、共同制造条件（双方分别书面确认）
- 板厂确认签署方：<填：板厂签署方>　日期：<填：YYYY-MM-DD>
- 装配厂确认签署方：<填：装配厂签署方>　日期：<填：YYYY-MM-DD>
- 共用能力版本原件文件名：<填：文件名>　SHA-256：<填：64位小写hex>

## 三、禁止替代
公开工艺能力网页、cam.json 设计复算、设计侧自评 DFM、场求解结果均不得替代责任方原件。

## 四、回填
原件与四字段 attestation（`original_file` / `signer` / `date` / `original_sha256`）到位后，用 `stage_c_plan.py` 的 `validate_stage_c_result` 验收；本模板不自动关闭契约或生产 HOLD。
""",
        "requests/C2_prototype_measurement.md": """# 阶段 C-2 作业单模板：BLUE 样机实测

> **TEMPLATE_NOT_ORIGINAL_NOT_ATTESTATION**：本文件是空白请求模板，**不是**实测记录、原始数据或签署 attestation；不得计入契约证据或 attestation 槽位。

**致**：样机实测（责任方签署）
**绑定 PCB SHA-256**：`0343af426f904608dfe89237bf2e5e55cf64f45fbb28be10b7ca43bf26b0cf26`
**A3 激励条件**：待设计侧给出有来源数值后冻结；当前 `filled_values=0`，本单**不预设**频率、上升沿与带宽。

## 一、测量点（位置锚定 A2 实测几何，见 stage_c_plan.json 的 measurement_points）
- MP-01：U2.30 源端 BLUE 对 GND 时域波形（含上升沿 / 过冲 / 振铃）
- MP-02：R8.1 负载端 BLUE 对 GND 时域波形（与 MP-01 同步、通道延迟校准）
- MP-03 / MP-04：BLUE 两个换层过孔近端 H 场扫掠（固定探头高度与步进）
- MP-05：对面参考铜最低覆盖段近场扫掠（与 MP-03/04 同设置对照）
- MP-06：3V3 电源轨纹波对照（排除电源耦合误判）

## 二、每点须交付
1. 原始采样数据（CSV / TDMS / 仪器原始二进制），截图不能替代。
2. 仪表型号、带宽、采样率 / RBW、探头型号与电容、地弹簧接法、触发、环境条件与标定照片。
3. 测量点相对 A2 坐标的位置说明。
4. 签署 attestation：`original_file` / `signer` / `date`（YYYY-MM-DD）/ `original_sha256`（64 位小写 hex）。

## 三、与 inbox 槽位交叉（不得重复计数或互相替代）
- `inbox/5`：L3 三色电流、C1c 有效容量、C1d 启动与负载阶跃。
- `inbox/4`：U3 / U4b / S2 结构实测。

## 四、禁止替代
Elmer 场求解结果、A2 几何覆盖比例、电源脚去耦回路直流网格复算、数据手册估算均不得写成实测，也不得据此声明 `proven_return_for_blue=true`。
""",
        "requests/C3_emc_thermal_plan.md": """# 阶段 C-3 作业单模板：EMC 认证与热实测计划

> **TEMPLATE_NOT_ORIGINAL_NOT_ATTESTATION**：本文件是空白请求模板，**不是**测试报告、认证结论或签署 attestation；不得计入契约证据或 attestation 槽位。

**致**：EMC / 热责任方（责任方签署）
**执行状态**：`execution_allowed=false`。仅在 A1 原件、A3 有来源数值、B 两档网格收敛、C1 共同制造条件冻结、C2 样机实测关闭后，方可执行并出报告。

## 一、冻结后需交付
1. EMC 预扫描与认证范围 / 标准 / 场地 / 限值计划及原始记录。
2. 热实测点、热电偶布置、环境箱与稳态判据计划及原始记录。
3. 每项附仪表/探头设置、环境条件、原始数据与签署 attestation。

## 二、前置门禁（全部为 True 才允许执行）
- `a1_originals_closed`：<填：false>
- `a3_sourced_values_closed`：<填：false>
- `b_two_mesh_converged`：<填：false>
- `c1_common_manufacturing_conditions_frozen`：<填：false>
- `c2_prototype_measurements_closed`：<填：false>

## 三、禁止替代
热仿真估算写成实测、近场扫描写成认证通过、未冻结设计/制造条件下出结论。
""",
    }
    for rel, content in text.items():
        (HERE / rel).write_text(content, encoding="utf-8")
    return {k: sha(HERE / k) for k in text}


def self_test() -> dict:
    cases = []

    def add(cid, ok, detail=""):
        cases.append({"id": cid, "status": "PASS" if ok else "FAIL", "detail": detail})

    plan = build()
    add("plan_schema_and_status", plan["schema"] == PLAN_SCHEMA
        and plan["status"] == "PLANNING_ONLY_NOT_EXECUTED")
    add("all_bindings_match_expected",
        plan["input_bindings"]["pcb_sha256"] == EXPECTED_PCB_SHA
        and plan["input_bindings"]["a2_geometry_sha256"] == EXPECTED_A2_SHA
        and plan["input_bindings"]["files_sha256"]["pcb"] == EXPECTED_PCB_SHA)
    add("three_c_items_present", [c["id"] for c in plan["c_items"]] ==
        ["C1_fab_assembly_dfm", "C2_prototype_measurement", "C3_emc_thermal"])
    add("zero_measured_values_filled", plan["boundaries"]["measured_values_filled"] == 0
        and all(c.get("conclusion") is None and c.get("status") == "PLANNING_ONLY_NOT_EXECUTED"
                for c in plan["c_items"])
        and all(p["measured_value"] is None and all(v is None for v in p["instrument_settings"].values())
                for p in plan["c_items"][1]["measurement_points"]))
    add("measurement_points_anchored_to_a2",
        len(plan["c_items"][1]["measurement_points"]) == 6
        and plan["c_items"][1]["measurement_points"][0]["anchor"]["coordinate_mil"] == [1200, 1237]
        and plan["c_items"][1]["measurement_points"][2]["anchor"]["via_id"] == "ffc409e3fd595bc0"
        and plan["c_items"][1]["measurement_points"][4]["anchor"]["covered_ratio"] == 0.192049)
    add("grounding_policy_registered",
        plan["grounding_policy"]["usable_as_model_assumption"] is True
        and plan["grounding_policy"]["usable_as_excitation"] is False)
    add("preflight_hold_intact",
        plan["input_bindings"]["files_sha256"]["preflight"]
        == sha(PREFLIGHT))
    add("inbox_crosswalk_read_only",
        len(plan["inbox_crosswalk"]) == 5
        and all("只读" in x["role"] or "共用" in x["role"] or "不得重复" in x["role"]
                for x in plan["inbox_crosswalk"]))
    add("c3_execution_blocked_by_prerequisites",
        plan["c_items"][2]["execution_allowed"] is False
        and not any(plan["c_items"][2]["prerequisites"].values()))
    add("cannot_prove_declared", len(plan["boundaries"]["cannot_prove"]) >= 4)

    tpl_sha = make_request_templates()
    add("three_request_templates_marked_non_original",
        len(tpl_sha) == 3 and all(
            "TEMPLATE_NOT_ORIGINAL_NOT_ATTESTATION" in (HERE / k).read_text(encoding="utf-8")
            for k in tpl_sha))

    # 以下负例全在系统临时目录，绝不落盘为真实证据
    with tempfile.TemporaryDirectory(prefix="stage_c_probe_") as td:
        t = Path(td)
        orig = t / "fab_capability_v1.pdf"
        orig.write_bytes(b"%PDF-1.7\nFAKE-ISOLATED-PROBE-ONLY\n")
        raw = t / "raw_mp01.csv"
        raw.write_text("t,v\n0,0\n", encoding="utf-8")
        base = {
            "schema": RESULT_SCHEMA,
            "pcb_sha256": EXPECTED_PCB_SHA,
            "plan_sha256": sha(HERE / "stage_c_plan.json"),
            "item_id": "C1_fab_assembly_dfm",
            "owner": "Board Fab QA",
            "original_file": orig.name,
            "original_sha256": sha(orig),
            "attestation": {"original_file": orig.name, "signer": "QA Manager",
                            "date": "2026-12-23", "original_sha256": sha(orig)},
            "no_simulation_as_measurement": True,
            "raw_data_files": [{"path": raw.name, "sha256": sha(raw)}],
            "source_of_truth": "signed_original",
            "instrument_settings": {"model": "isolated-probe"},
        }
        add("validator_accepts_complete_result",
            validate_stage_c_result(base, plan, t)["ok"],
            str(validate_stage_c_result(base, plan, t)["errors"]))

        mut = dict(base, pcb_sha256="0" * 64)
        add("reject_pcb_sha_drift", not validate_stage_c_result(mut, plan, t)["ok"])
        mut = dict(base, plan_sha256="0" * 64)
        add("reject_plan_sha_drift", not validate_stage_c_result(mut, plan, t)["ok"])
        mut = dict(base, attestation=dict(base["attestation"], signer="<填：签署方>"))
        add("reject_placeholder_signer", not validate_stage_c_result(mut, plan, t)["ok"])
        mut = dict(base, attestation=dict(base["attestation"], original_sha256="0" * 64))
        add("reject_attestation_sha_mismatch", not validate_stage_c_result(mut, plan, t)["ok"])
        mut = dict(base, original_file=str(orig))
        add("reject_absolute_original_path", not validate_stage_c_result(mut, plan, t)["ok"])
        mut = dict(base, original_file="runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/requests/C1_fab_assembly_dfm.md")
        add("reject_request_template_as_original", not validate_stage_c_result(mut, plan, t)["ok"])
        mut = dict(base, raw_data_files=[])
        add("reject_missing_raw_data", not validate_stage_c_result(mut, plan, t)["ok"])
        mut = dict(base, instrument_settings={})
        add("reject_missing_instrument_settings", not validate_stage_c_result(mut, plan, t)["ok"])
        mut = dict(base, source_of_truth="field_solve")
        add("reject_field_solve_as_measurement", not validate_stage_c_result(mut, plan, t)["ok"])
        mut = dict(base, no_simulation_as_measurement=False)
        add("reject_unsafeguarded_result", not validate_stage_c_result(mut, plan, t)["ok"])
        c3 = dict(base, item_id="C3_emc_thermal")
        add("reject_c3_without_frozen_prerequisites", not validate_stage_c_result(c3, plan, t)["ok"])
        c3_ok = dict(c3, prerequisites_frozen={k: True for k in plan["c_items"][2]["prerequisites"]})
        add("accept_c3_when_prerequisites_frozen", validate_stage_c_result(c3_ok, plan, t)["ok"],
            str(validate_stage_c_result(c3_ok, plan, t)["errors"]))
        # 真实隔离负例：复制全部输入到临时目录后篡改，validate_inputs 必须拒绝
        import shutil
        iso = t / "iso_inputs"
        iso.mkdir()
        iso_inputs = {k: iso / v.name for k, v in INPUTS.items()}
        for k, v in INPUTS.items():
            shutil.copyfile(v, iso_inputs[k])
        try:
            validate_inputs(iso_inputs)
            add("isolated_inputs_untampered_pass", True)
        except PlanError as e:
            add("isolated_inputs_untampered_pass", False, str(e))
        bad_a2 = json.loads(iso_inputs["a2_geometry"].read_text(encoding="utf-8"))
        bad_a2["blue"]["segment_count"] = 4
        iso_inputs["a2_geometry"].write_text(json.dumps(bad_a2), encoding="utf-8")
        try:
            validate_inputs(iso_inputs)
            add("reject_tampered_a2_geometry", False)
        except PlanError:
            add("reject_tampered_a2_geometry", True)
        shutil.copyfile(A2_GEOMETRY, iso_inputs["a2_geometry"])
        bad_pf = json.loads(iso_inputs["preflight"].read_text(encoding="utf-8"))
        bad_pf["production_release"] = True
        iso_inputs["preflight"].write_text(json.dumps(bad_pf), encoding="utf-8")
        try:
            validate_inputs(iso_inputs)
            add("reject_production_release_flip", False)
        except PlanError:
            add("reject_production_release_flip", True)
        shutil.copyfile(PREFLIGHT, iso_inputs["preflight"])
        bad_sk = json.loads(iso_inputs["skeleton"].read_text(encoding="utf-8"))
        bad_sk["a3_excitation_and_boundaries"]["slots"][0]["value"] = "10 MHz"
        iso_inputs["skeleton"].write_text(json.dumps(bad_sk), encoding="utf-8")
        try:
            validate_inputs(iso_inputs)
            add("reject_a3_excitation_filled", False)
        except PlanError:
            add("reject_a3_excitation_filled", True)

    return {
        "verdict": "PASS" if all(c["status"] == "PASS" for c in cases) else "FAIL",
        "total": len(cases),
        "passed": sum(1 for c in cases if c["status"] == "PASS"),
        "cases": cases,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        out = self_test()
        (HERE / "stage_c_probes.json").write_text(
            json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("self-test:", out["verdict"], f"{out['passed']}/{out['total']}")
        for c in out["cases"]:
            if c["status"] == "FAIL":
                print("  FAIL:", c["id"], c["detail"])
        return 0 if out["verdict"] == "PASS" else 1
    make_request_templates()
    plan = build()
    (HERE / "stage_c_plan.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("stage C plan:", plan["status"], "| points:",
          len(plan["c_items"][1]["measurement_points"]),
          "| measured_values_filled:", plan["boundaries"]["measured_values_filled"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
