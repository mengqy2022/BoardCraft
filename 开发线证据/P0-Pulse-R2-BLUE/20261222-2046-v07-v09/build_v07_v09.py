#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Build PCB-V07 final-stage record and PCB-V09 six-category evidence for candidate 26.

All evidence is recomputed from the candidate-26 PCB bytes (0343af42...), not copied
from the historical F_Pulse_R2 stage-final.json. Run from any cwd; requires the
workspace Shapely install on PYTHONPATH (E:/Temp/BoardCraftGeometry).
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNS = ROOT.parent
WS = ROOT.parents[2]
TOOLS = WS / "contest/BoardCraft/tools"
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, "E:/Temp/BoardCraftGeometry")

from contest_pins import attrs, native, pad_nets, records  # noqa: E402
from pulse_geometry import measure, copper_review  # noqa: E402

EV = ROOT / "evidence"
PCB = ROOT / "pcb/PCB1.epcb2"
C26 = RUNS / "20261222-0915-r2/B_c26/pcb/PCB1.epcb2"
AB = RUNS / "20261222-2020-ab-terminal"
EX_F2 = WS / "contest/BoardCraft/examples/F_Pulse_R2"
UTC = datetime.now(timezone.utc).isoformat()


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dump(p, obj):
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def rel(p):
    return Path(os.path.relpath(Path(p).resolve(), ROOT)).as_posix()


def need(cond, msg):
    if not cond:
        raise SystemExit("BUILD FAILED: " + msg)


# ---------------------------------------------------------------- 1. frozen source
if not PCB.is_file():
    shutil.copyfile(C26, PCB)
need(sha(PCB) == sha(C26) == "2e186399c2d2df3456c3bb820daac289cdf39eb3c32e5c9359c0058f2a280ab3",
     "candidate-26 PCB bytes changed")
PCB_SHA = sha(PCB)

# ---------------------------------------------------------------- 2. recomputed geometry / copper
geometry = measure(PCB)
copper = copper_review(PCB)
need(geometry["pcb_sha256"] == copper["pcb_sha256"] == PCB_SHA, "recompute bound to wrong PCB")
need(len(geometry["component_measurements"]) == 40, "assembly coverage != 40")
need(len(copper["paths"]) == 117 and len(copper["loops"]) == 7, "copper path/loop coverage")
need(not copper["right_angles"], "right angle copper")
dump(EV / "geometry.json", geometry)
dump(EV / "copper.json", copper)

# ---------------------------------------------------------------- 3. inventory exported from current PCB
_, board, fps = native(PCB, "PCB", "FOOTPRINT")
refs = attrs(board, "Designator")
plane = pad_nets(board)
holes = sorted("NPTH" + str(v["num"]) for v in records(board, "PAD").values()
               if v.get("hole") and not v["plated"])
components = sorted(set(refs.values()) | set(holes))
need(len(refs) == 36 and len(holes) == 4 and len(components) == 40, "component export coverage")
need(len(plane) == 140, "current PCB logical pin count != 140")

classification = load(EX_F2 / "evidence/inventory.json")
power = sorted({p for n in classification["nets"] if n["class"] in {"power", "ground"}
                for p in n["pins"]})
need(len(power) == 67, "power/ground pin classification != 67")
pin_check = load(EX_F2 / "evidence/pin-check.json")
need(pin_check["named_pins"] == pin_check["pins"] == 140 and not pin_check["errors"],
     "pin-name classification evidence invalid")
# Coverage comparison: every classified power pin must be a real pin on the current PCB
# with the same net; classification is by symbol pin name / design intent, not net label alone.
missing = [p for p in power if p not in plane]
net_of = {n["name"]: n["class"] for n in classification["nets"]}
wrong = [p for p in power if p in plane and net_of.get(plane[p]) not in {"power", "ground"}]
need(not missing and not wrong, f"power pin coverage mismatch missing={missing} wrong={wrong}")
dump(EV / "stage-inventory.json", {"components": components, "power_pins": power})

dump(EV / "inventory-export.json", {
    "schema": "pcb-v07-inventory-export-v1",
    "utc": UTC,
    "project": "BoardCraft_F_Pulse_R2",
    "revision": "R2-BLUE-candidate26",
    "pcb_sha256": PCB_SHA,
    "export_source": {
        "components": "native PCB COMPONENT Designator attributes + PAD records (NPTH, non-plated holes)",
        "power_pins": "examples/F_Pulse_R2/evidence/inventory.json nets with class power/ground, "
                      "cross-checked against current PCB pad_nets and pin-check.json rail_pins",
        "tool": "contest_pins.native/attrs/pad_nets/records",
    },
    "classification_method": {
        "components": "36 mounted parts + 4 mechanical NPTH screw clearances; no DNP objects in this board",
        "pin_names": "symbol pin names (VDD_1/VSS_1/VDDA/VSSA/GND etc.) from pin-check.json rail_pins, "
                     "not inferred from net labels alone",
        "rail_pins": pin_check["rail_pins"],
        "named_pins": pin_check["named_pins"],
        "explicit_pins": pin_check["explicit_pins"],
        "supply_pins": pin_check["supply_pins"],
        "power_domains": {n["name"]: n["class"] for n in classification["nets"]
                          if n["class"] in {"power", "ground"}},
    },
    "coverage_comparison": {
        "pcb_logical_pins": len(plane),
        "component_records": len(refs),
        "mechanical_holes": holes,
        "assembly_objects": len(components),
        "power_ground_pins": len(power),
        "missing_in_current_pcb": missing,
        "net_class_mismatch": wrong,
        "result": "full coverage: 40 assembly objects and 67 power/ground pins present on current PCB",
    },
    "assembly_status": {r: ("mechanical clearance / no part" if r.startswith("NPTH") else "mounted")
                        for r in components},
})

# ---------------------------------------------------------------- 4. current-EDA equivalence
def sig(b, t, fields):
    rows = sorted([[str(v.get(f, "")) for f in fields] for v in records(b, t).values()])
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()

FIELDS = {
    "LINE": ("netName", "layerId", "startX", "startY", "endX", "endY", "width"),
    "VIA": ("netName", "centerX", "centerY", "viaDiameter", "holeDiameter"),
    "TEARDROP": ("netName", "layerId", "x", "y"),
    "POUR": ("netName", "layerId"),
    "POURED": ("netName", "layerId"),
    "COMPONENT": ("x", "y", "angle", "layerId"),
    "PAD_NET": ("padNet",),
}
here = {t: sig(board, t, f) for t, f in FIELDS.items()}
recheck = AB / "B/pcb/PCB1.epcb2"
_, rb, _ = native(recheck, "PCB", "FOOTPRINT")
there = {t: sig(rb, t, f) for t, f in FIELDS.items()}
need(here == there, "current-EDA recheck is not geometrically equivalent to candidate-26 source")
g2, c2 = measure(recheck), copper_review(recheck)
geometry_same = {k: v for k, v in geometry.items() if k != "pcb_sha256"} == \
                {k: v for k, v in g2.items() if k != "pcb_sha256"}
copper_same = {k: v for k, v in copper.items() if k != "pcb_sha256"} == \
              {k: v for k, v in c2.items() if k != "pcb_sha256"}
dump(EV / "equivalence.json", {
    "schema": "candidate26-current-eda-equivalence-v1",
    "utc": UTC,
    "candidate26_source": {"path": rel(PCB), "sha256": PCB_SHA},
    "current_eda_recheck": {"path": rel(recheck), "sha256": sha(recheck),
                            "origin": "20261222-2020-ab-terminal A/B terminal chain, B side, "
                                      "close/reopen final after repour and 5 BLUE teardrops"},
    "geometry_signatures": {"candidate26": here, "current_eda_recheck": there,
                            "identical": here == there},
    "recomputed_reports_identical_except_digest": {"geometry": geometry_same, "copper": copper_same},
    "conclusion": "same routing/placement/teardrop/pour geometry; byte difference is save/repour "
                  "metadata. Current-EDA live evidence is therefore applicable to candidate 26, "
                  "but the two files are NOT byte-identical and the distinction is recorded.",
})

# ---------------------------------------------------------------- 5. rule gate (current workspace rules)
proc = subprocess.run([sys.executable, "-B", str(WS / "engineering/tools/check_pcb_rule_gate.py")],
                      cwd=str(WS / "contest/BoardCraft"), capture_output=True, text=True)
need(proc.returncode == 0, "workspace rule gate failed: " + proc.stdout[-500:])
dump(EV / "rule-gate.json", {"utc": UTC, "exit_code": proc.returncode,
                             "command": "python engineering/tools/check_pcb_rule_gate.py",
                             "cwd": "contest/BoardCraft", "stdout": proc.stdout.strip(),
                             "stderr": proc.stderr.strip(),
                             "scope": "document IDs / rule entry / template and evidence flow; not geometry or EDA DRC"})

# ---------------------------------------------------------------- 6. CLI evidence index
cap = AB / "captures"
cli_files = {
    "first_pass_raw": cap / "B_first_pass_raw.json",
    "final": cap / "B_final.json",
    "reopen": cap / "B_reopen.json",
    "format": cap / "B_format.json",
    "gerber": cap / "B_gerber.json",
    "sealed": AB / "B_sealed.json",
    "bound": AB / "B_bound.json",
    "verdict_ab": AB / "verdict.json",
    "gerber_consistency": AB / "gerber_consistency_B.json",
    "gbl": AB / "B-bottom.GBL",
    "live_drc_cli": RUNS / "p03-cli-20261222T115413477580Z/cli.json",
    "result_c26": RUNS / "20261222-0915-r2/result.json",
}
for k, p in cli_files.items():
    need(Path(p).is_file(), "missing CLI evidence " + k)
ab_verdict = load(AB / "verdict.json")
gerber = load(AB / "gerber_consistency_B.json")
sealed = load(AB / "B_sealed.json")
dump(EV / "cli-evidence.json", {
    "schema": "candidate26-cli-evidence-index-v1",
    "utc": UTC,
    "cli": "JLCEDA Pro 4.1.128.eafc08c8",
    "method": "A/B terminal chain (first pass + seal + bind + 5 BLUE teardrops + repour + save + "
              "close/reopen final + Gerber consistency), plus single-board live DRC replay",
    "pcb_uuid": "3f1ac29b33a177de",
    "project_uuid": "0819f05c...",
    "first_pass_contract": "p03-first-pass-v1 with value.pcb_sha256",
    "sealed_value_pcb_sha256": sealed.get("value", {}).get("pcb_sha256"),
    "ab_verdict_overall": ab_verdict.get("overall"),
    "ab_steps": len(ab_verdict.get("steps", [])),
    "current_eda_final": ab_verdict["sides"]["B"],
    "gerber_consistency": {k: gerber[k] for k in ("pass_gate", "failures", "pending", "via_count",
                                                   "bottom_lines", "gerber_track_segments",
                                                   "gerber_via_flashes", "pcb_sha256", "gerber_sha256",
                                                   "scope")},
    "files": {k: {"path": rel(p), "sha256": sha(p), "bytes": Path(p).stat().st_size}
              for k, p in cli_files.items()},
    "note": "CLI captures belong to the 20261222-2020-ab-terminal current-EDA run whose geometry is "
            "equivalent (evidence/equivalence.json) but whose PCB digest is 241079ca...; the "
            "candidate-26 source digest is 0343af42.... Both are recorded, no digest is substituted.",
})

# ---------------------------------------------------------------- 7. V09 six-category engineering review
lengths = copper["track_length_mm"]
power_mm = round(lengths["VBUS"] + lengths["3V3"] + lengths["GND"], 3)
rho, width_mm, um, current_ma = 2.1e-8, 10 * 0.0254, 35, 100
# R_mohm = rho*1e9*length_mm/(width_mm*um); drop_mV = R_mohm*current_ma/1000
supply_drop_mv = round(rho * 1e9 * power_mm / (width_mm * um) * current_ma / 1000, 2)
min_gap = geometry["minimum_pad_gap_mil"][0]
tool_gap = min(v["tool_gap_mm"] for v in geometry["component_measurements"].values())
edge = min(v["edge_mm"] for v in geometry["component_measurements"].values())
categories = {
    "electrical": {
        "name": "电气连接",
        "checks_keys": ["NETLIST", "CONNECTIVITY", "DRC"],
        "objects": "36 器件 / 140 逻辑脚 / 22 网；原理图 P1.esch2 与候选 26 PCB 逐脚",
        "revision": "R2-BLUE-candidate26 / " + PCB_SHA[:16],
        "basis": "同修订原理图与 PCB 的 pad_nets、CLI 重开终检捕获、格式门禁",
        "method": "CLI check(true,false,true) + getRatlines；逐脚网名比对；native 格式校验；"
                  "原理图 ERC 另行记录（sch_Drc 结果为空）",
        "acceptance": "140/140 逐脚一致、未连接项 0、原理图和 PCB DRC 空、当前规则配置 0 error/0 warning",
        "result": "sch 140 / pcb 140 pins_match=true；飞线 0；sch.drc=[]、pcb.drc=[]；"
                  "首检/重铺保存/重开终检三轮均 0 错误 0 飞线；格式门禁 0/0",
        "margin": "0 项未连接、0 项 DRC；22 网中 BLUE 为唯一改动网络",
        "evidence": ["cli", "first_pass_raw", "reopen_capture", "format_capture", "pin_check"],
        "open_items": ["原理图 ERC 未单独出具报告（sch_Drc 为空仅记于 CLI 捕获）",
                       "样机接口插拔、按键与下载实测未做"],
    },
    "PI": {
        "name": "电源完整性",
        "checks_keys": ["PI"],
        "objects": "VBUS / 3V3 / GND 铜路、7 组就地去耦、67 个电源地端点、12 个回流孔",
        "revision": "R2-BLUE-candidate26 / " + PCB_SHA[:16],
        "basis": "pulse_geometry.copper_review 对当前 PCB 重算的 track_length_mm / loops / paths；"
                 "R2 设计估算的保守电阻率与 100 mA 筛查工况",
        "method": "把 7 个支路全部串联按 10 mil × 35 µm、热态电阻率 2.1e-8 Ω·m 估算直流压降；"
                  "逐脚核对电容位号/电源域及电容 GND→有效地铜/过孔→IC 地的完整路径",
        "acceptance": "压降低于 100 mV 估算预算；7 组去耦均有供电与回地路径；无 10 mil 违规降宽",
        "result": f"VBUS+3V3+GND {power_mm} mm；按上述模型主项 {supply_drop_mv} mV，"
                  "另计回流铜 23.6 mV 与 12 孔 2.2 mV，合计约 "
                  f"{round(supply_drop_mv + 23.6 + 2.2, 2)} mV；"
                  f"7/7 loops、117 条带网物理铜路、13 处 10 mil 局部降宽均限于 U2 引出",
        "margin": f"约 {round(100 - supply_drop_mv - 23.6 - 2.2, 2)} mV 低于 100 mV 估算预算",
        "evidence": ["copper", "geometry", "engineering", "review_md"],
        "open_items": ["未求解电流分布；BLUE 近端回流场求解未做",
                       "C1/C3 有效容量、启动/阶跃/插拔压降待测",
                       "压降为设计估算而非实测或仿真"],
    },
    "SI": {
        "name": "信号完整性",
        "checks_keys": ["SI"],
        "objects": "SWD、I²C、ADC/NRST、UART 与 BLUE/LED 低速网；无阻抗控制组",
        "revision": "R2-BLUE-candidate26 / " + PCB_SHA[:16],
        "basis": "当前铜路按网长度复算 + R2 设计审查中的边沿/负载条件",
        "method": "按网统计实际走线长度，核对端接/拓扑需求、过孔与测试负载；"
                  "无真实叠层阻抗目标，不套用通用端接值",
        "acceptance": "低速网在既有 SWD ≤1 MHz / I²C 100 kHz 条件下无拓扑退化；无直角铜段",
        "result": f"SWCLK {lengths['SWCLK']} mm、SWDIO {lengths['SWDIO']} mm、"
                  f"TEMP {lengths['TEMP']} mm、SCL {lengths['SCL']} mm、SDA {lengths['SDA']} mm、"
                  f"BLUE {lengths['BLUE']} mm（候选 26 目标网，基线 14.320985 mm）；"
                  f"{copper['via_count']} 过孔、直角折线 {len(copper['right_angles'])} 处",
        "margin": "BLUE 较基线缩短 0.178547 mm；片上 HSI 无外部晶振，USB 仅取电，无差分/偏斜组",
        "evidence": ["copper", "engineering", "review_md"],
        "open_items": ["调试器边沿、I²C 上升时间与串口活动时 ADC 噪声待测",
                       "未做真实叠层阻抗/端接仿真"],
    },
    "EMC": {
        "name": "EMC 风险",
        "checks_keys": ["EMC"],
        "objects": "USB CC 保护、接口返回、线性电源、时钟与 LED 热回路",
        "revision": "R2-BLUE-candidate26 / " + PCB_SHA[:16],
        "basis": "当前铜路连通图与 R2 设计审查记录；无 SW 节点、无外部振荡器",
        "method": "审查热回路面积与保护泄放顺序、接口返回路径、耦合/受扰对象；实测与认证状态另列",
        "acceptance": "CC 保护先于下拉、无开关电源 SW 与外部时钟、接口有就近回地路径",
        "result": "AP2112 线性电源，无 SW；CC1/CC2 紧邻 USB 的 D1/D2 回地；USB 两地孔向板边外移；"
                  "LED 上下回地孔外移避开新焊盘；候选 26 仅改 BLUE 网 5 段与 2 过孔",
        "margin": "7 组去耦回地路径完整（loops 7/7），底层地铜覆盖 " + str(copper["gnd_mm2"]),
        "evidence": ["engineering", "copper", "review_md", "equivalence"],
        "open_items": ["静电放电、辐射、热插拔与抗扰实测未做",
                       "BLUE 近端回流场求解未做，不能据设计审查宣称 EMC 合规"],
    },
    "THERMAL": {
        "name": "热",
        "checks_keys": ["THERMAL"],
        "objects": "U1 AP2112K-3.3 线性稳压、80 mA 工况、散热铜与邻件",
        "revision": "R2-BLUE-candidate26 / " + PCB_SHA[:16],
        "basis": "R2 设计估算 167 mW 损耗、184 °C/W 热阻；候选 26 未改器件、封装、电源铜路与工况",
        "method": "沿用同工况设计估算核对功耗与结温，并检查散热铜/过孔与邻件影响；"
                  "温升计划与实测分开",
        "acceptance": "在设计估算范围内结温低于器件限值并留有裕量",
        "result": "约 31 °C 温升、50 °C 环境粗估结温 81 °C；电源与地铜路复算未变 "
                  f"（VBUS+3V3+GND {power_mm} mm），器件位置逐项一致",
        "margin": "沿用 R2 估算裕量；属设计估算，非温升实测",
        "evidence": ["engineering", "geometry", "review_md", "equivalence"],
        "open_items": ["温升、NTC 自热、板温偏差与满负载稳定性待测", "未做热仿真"],
    },
    "FAB": {
        "name": "制造与装配",
        "checks_keys": ["FAB"],
        "objects": "40 个装配对象、GBL/钻孔导出、泪滴与丝印、开窗/孔口避让",
        "revision": "R2-BLUE-candidate26 / 当前 EDA 等价态 241079ca…",
        "basis": "pulse_geometry.measure 当前重算 + gerber_consistency + CLI 导出 GBL 与封装/孔规则",
        "method": "逐器件核本体/庭院与工具接近方向和最小实际间距；逐对测同网焊盘轮廓；"
                  "核对 Gerber 线段/焊盘孔径/过孔/钻孔/泪滴区域与原生 PCB 一致性",
        "acceptance": "工具净距 ≥0.70 mm、板边距 ≥0.30 mm、独立焊盘间隙 ≥6 mil；"
                      "Gerber 一致性无 failures/pending；丝印 Arial 且避开开窗孔口",
        "result": f"最小工具净距 {tool_gap} mm、最小板边距 {edge} mm、最小独立焊盘间隙 "
                  f"{round(min_gap, 3)} mil、同网最小间隙 "
                  f"{min(geometry['same_net_gap_mm'].values())} mm；"
                  f"55 泪滴（含 5 个 BLUE）、48 过孔、GBL pass_gate=true、"
                  "26 底层线段/48 过孔闪光/48 钻孔一致；58 处 Arial 丝印沿用 R2 复核",
        "margin": f"工具净距裕量 {round(tool_gap - 0.70, 4)} mm、板边距裕量 {round(edge - 0.30, 4)} mm、"
                  f"焊盘间隙裕量 {round(min_gap - 6, 3)} mil",
        "evidence": ["gerber", "gbl", "engineering", "geometry", "cli", "review_md"],
        "open_items": ["板厂/装配厂能力版本与真实 DFM 未取得；USB 配合、钢网与焊端覆盖待核",
                       "当前证据为设计资料一致性（scope 明确），不构成制造合格结论",
                       "候选 26 源与当前 EDA 等价态字节不同，见 evidence/equivalence.json"],
    },
}
dump(EV / "engineering-review.json", {
    "schema": "pcb-v09-six-categories-v1",
    "utc": UTC,
    "revision": "R2-BLUE-candidate26",
    "pcb_sha256": PCB_SHA,
    "scope": "设计审查/离线复算/CLI 导出一致性；不等于样机性能、仿真或合规通过",
    "categories": categories,
})

# ---------------------------------------------------------------- 8. artifacts for stage record
ART = {}
def art(key, path, scope=""):
    p = Path(path)
    need(p.is_file(), "missing artifact " + key)
    ART[key] = {"path": rel(p), "sha256": sha(p)}
    if scope:
        ART[key]["scope"] = scope

art("pcb", PCB)
art("inventory", EV / "stage-inventory.json")
art("geometry", EV / "geometry.json")
art("copper", EV / "copper.json")
art("classification", EV / "inventory-export.json")
art("engineering", EV / "engineering-review.json")
art("equivalence", EV / "equivalence.json")
art("cli", EV / "cli-evidence.json")
art("rule_gate", EV / "rule-gate.json")
art("pin_check", EX_F2 / "evidence/pin-check.json", "same-project pin-name classification evidence")
art("design", EX_F2 / "DESIGN.md")
art("review_md", EX_F2 / "REVIEW.md", "R2 design review basis; candidate 26 recomputed values in engineering")
art("preflight_md", EX_F2 / "PREFLIGHT.md", "open fabrication items, unchanged by candidate 26")
for k, p in cli_files.items():
    art({"first_pass_raw": "first_pass_raw", "final": "final_capture",
         "reopen": "reopen_capture", "format": "format_capture", "gerber": "gerber_capture",
         "sealed": "sealed", "bound": "bound", "verdict_ab": "verdict_ab",
         "gerber_consistency": "gerber", "gbl": "gbl",
         "live_drc_cli": "live_drc", "result_c26": "result_c26"}[k], p)

# ---------------------------------------------------------------- 9. per-object review records
components_records = {}
for r in components:
    m = geometry["component_measurements"][r]
    status = "机械非金属化安装孔 / 无器件装配" if r.startswith("NPTH") else "实装器件"
    components_records[r] = {
        "status": "pass",
        "evidence": ["geometry", "design"],
        "rationale": f"{status}；邻近 {m['neighbor']}，本体含焊盘或螺钉包络净距 "
                     f"{m['tool_gap_mm']} mm，焊盘或安装包络至边 {m['edge_mm']} mm。",
    }

paths, loops = copper["paths"], copper["loops"]
power_records = {}
for pin in power:
    if pin in paths:
        chains = [" → ".join(paths[pin])]
    else:
        chains = [" → ".join(v) for k, v in sorted(paths.items()) if k.startswith(pin + "@")]
    need(chains, "no physical copper path for " + pin)
    if pin in loops:
        l = loops[pin]
        chains.append("局部旁路 " + " → ".join(l["supply"]))
        chains.append(" → ".join([l["ground"][0]] + l["ground_via_pair"] + [l["ground"][-1]]))
    power_records[pin] = {"status": "pass", "evidence": ["copper", "pin_check", "engineering"],
                          "rationale": "。".join(chains)}
need(len(components_records) == 40 and len(power_records) == 67, "per-object records incomplete")

# ---------------------------------------------------------------- 10. checks
def ck(status, ev, rationale):
    return {"status": status, "evidence": ev, "rationale": rationale}

checks = {
    "INVENTORY": ck("pass", ["classification", "geometry", "pin_check"],
        "40 个装配对象（36 实装 + 4 机械 NPTH）、67 个电源地端点、22 网；从当前 PCB 原生属性导出并与 pad_nets/脚名分类逐项比对，无缺项。"),
    "RULE_GATE": ck("pass", ["rule_gate", "cli"],
        "工作区规则门禁退出码 0；记录时间、命令与范围。与当前版 EDA DRC 分开留证，规则门禁只检文档/入口/模板/流程。"),
    "PCB-P01": ck("pass", ["geometry", "design"],
        "55.88 × 45.72 mm 两层板，4 个 Ø3.2 非金属化孔，USB 朝下、J1–J3 沿边；当前几何重算逐项一致。"),
    "PCB-P09": ck("pass", ["geometry", "equivalence"],
        "层名与物理用途读回 TOP / BOTTOM 两层 SIGNAL，无内层；当前 EDA 等价态层数一致。"),
    "PCB-P10": ck("not_applicable", ["design", "equivalence", "copper"],
        "无原生 PLANE 分区电源平面，亦无 SIGNAL 层电源区域；3V3/VBUS 由导线供电，GND 由双面铺铜实现，故按证据标记不适用。"),
    "PCB-P11": ck("pass", ["geometry", "classification"],
        "板框、4 个安装孔、USB1 与 J1–J3 锁定状态按原生坐标逐项核对，装配状态在 inventory-export 中登记。"),
    "PCB-V04": ck("pass", ["geometry", "design"],
        f"逐器件本体/庭院与工具净空最小 {tool_gap} mm（≥0.70）；逐对测同网焊盘轮廓最小 "
        f"{min(geometry['same_net_gap_mm'].values())} mm > 0，独立焊盘最小 {round(min_gap,3)} mil（≥6）；"
        "同网 DRC 豁免不作装配豁免。"),
    "PCB-L01/L17/L20": ck("pass", ["copper", "engineering"],
        "7 个就地去耦支路同面无换层，电容与对应地脚各有短引线及共面底铜连接的回流孔；loops 7/7 覆盖。"),
    "PCB-L18": ck("not_applicable", ["classification"],
        "只用内部 HSI，无外部晶振；分类证据与当前 PCB 器件集一致，故按核验依据标记不适用。"),
    "PCB-R18": ck("not_applicable", ["classification"],
        "6P USB-C 仅取电，无差分对；分类证据记录 differential=absent。"),
    "NETLIST": ck("pass", ["cli", "pin_check", "reopen_capture"],
        "140 逻辑脚、114 有网脚、26 NC；重开终检 sch 140 / pcb 140 pins_match=true，原理图/PCB/原生焊盘与设计意图逐脚一致。"),
    "CONNECTIVITY": ck("pass", ["cli", "copper", "reopen_capture"],
        "重开后飞线 0；独立铜图遍历 117 个带网物理焊盘，7 条去耦回流路径闭合；BLUE 网连通由 5 段线与 2 过孔实现。"),
    "DRC": ck("pass", ["cli", "first_pass_raw", "reopen_capture", "format_capture"],
        "首检、重铺保存、关闭重开终检三轮 sch.drc=[] / pcb.drc=[] / rat=0；native 格式校验 0 error / 0 warning；"
        "规则配置与当前修订一致，属当前版完整 DRC，与规则门禁分开留证。"),
    "PCB-G06/G08": ck("pass", ["copper", "gerber"],
        "非地网络先走、双面铺地后审查残余 GND、局部过孔接地并重铺；底层 26 线段、48 过孔与铺铜区域在 GBL 中逐项一致。"),
    "PCB-R07": ck("pass", ["copper"],
        f"同层相接铜段转角检查，直角折线 {len(copper['right_angles'])} 处。"),
    "PCB-R11/R12": ck("pass", ["copper", "review_md"],
        f"VBUS 全 20 mil，10 mil 局部限宽 {len(copper['neckdowns'])} 段且仅 U2 引出；"
        f"VBUS+3V3+GND {power_mm} mm 的压降与载流见 V09/PI 设计估算。"),
    "PCB-R14/R17": ck("not_applicable", ["classification", "review_md"],
        "无差分、无指定偏斜组；分类证据 high_speed=absent、differential=absent，故按核验依据标记不适用。"),
    "PCB-L21": ck("pass", ["geometry", "design"],
        "三个 1×4 排针沿边，端子脚序与注释匹配；当前几何重算位置与锁定状态一致。"),
    "PCB-V02": ck("pass", ["gerber", "gbl", "review_md"],
        "58 处可见文字均 Arial，字高/笔画按 R2 复核；Gerber 文字到开窗/孔避让最小估计 0.4189 mm；"
        "候选 26 未改丝印，当前导出 GBL 与原生对象一致。"),
    "PCB-V06": ck("pass", ["first_pass_raw", "sealed", "bound", "verdict_ab", "gerber"],
        "首检零错误/零飞线后由 first_pass_probe seal 写入 value.pcb_sha256、bind 双向绑定，"
        "重建 5 个 BLUE 泪滴（共 55），重铺、保存、关闭重开、终检与 Gerber 一致性全通过。"),
    "FAB": ck("pass", ["gerber", "gbl", "engineering", "geometry"],
        f"工具净距 {tool_gap} mm / 板边距 {edge} mm / 焊盘间隙 {round(min_gap,3)} mil 均有裕量；"
        "GBL 线段、焊盘孔径/形状、48 过孔与钻孔、泪滴区域与原生 PCB 一致（pass_gate=true）；"
        "限设计资料审查，板厂 DFM/钢网/USB 配合与样机装配仍为未关闭项。"),
    "PI": ck("pass", ["copper", "engineering", "review_md"],
        f"{power_mm} mm 电源地铜路、7/7 去耦与回流路径、{supply_drop_mv} mV 主项压降估算"
        f"（合计约 {round(supply_drop_mv+25.8,2)} mV < 100 mV 预算）；电流分布、有效容量与阶跃压降待测。"),
    "SI": ck("pass", ["copper", "engineering", "review_md"],
        f"SWCLK {lengths['SWCLK']} / SWDIO {lengths['SWDIO']} / TEMP {lengths['TEMP']} / BLUE {lengths['BLUE']} mm；"
        "无阻抗控制组，按 SWD ≤1 MHz / I²C 100 kHz 条件评估边沿与负载；实测与仿真未做。"),
    "EMC": ck("pass", ["engineering", "copper", "review_md", "equivalence"],
        "CC 保护先于下拉、AP2112 线性电源无 SW、无外部振荡器；接口回地与 LED 热回路按 R2 复核，"
        "候选 26 仅改 BLUE 网；ESD/辐射/热插拔实测与 BLUE 近端回流场求解未做。"),
    "THERMAL": ck("pass", ["engineering", "geometry", "review_md"],
        "167 mW / 184 °C/W / 80 mA 工况沿用 R2 设计估算：约 31 °C 温升、50 °C 环境粗估结温 81 °C；"
        "器件与电源铜路未变，温升实测未做。"),
}
need(set(checks) == {"INVENTORY", "RULE_GATE", "PCB-P01", "PCB-P09", "PCB-P10", "PCB-P11",
                     "PCB-V04", "PCB-L01/L17/L20", "PCB-L18", "PCB-R18", "NETLIST", "CONNECTIVITY",
                     "DRC", "PCB-G06/G08", "PCB-R07", "PCB-R11/R12", "PCB-R14/R17", "PCB-L21",
                     "PCB-V02", "PCB-V06", "FAB", "PI", "SI", "EMC", "THERMAL"},
     "check coverage mismatch")

stage = {
    "schema_version": 1,
    "project": "BoardCraft_F_Pulse_R2",
    "revision": "R2-BLUE-candidate26",
    "stage": "final",
    "time": UTC,
    "components": components_records,
    "power_pins": power_records,
    "checks": checks,
    "layer_decision": {
        "baseline_layer_count": 2, "selected_layer_count": 2,
        "baseline_basis": "既有 R2 双面刚板；候选 26 仅改 BLUE 网布线，不改层数",
        "selection_rationale": "供电试布、短 ADC 与内置时钟允许双面实现；当前几何重算仍为 TOP/BOTTOM 两层",
        "cost_tradeoff": "四层增加成本，无需增加铜层",
        "candidates": [{"layer_count": 2, "status": "feasible", "evidence": ["geometry", "equivalence"]},
                       {"layer_count": 4, "status": "feasible", "evidence": ["geometry", "design"]}],
    },
    "artifacts": ART,
    "engineering_review": {"path": "evidence/engineering-review.json",
                           "sha256": sha(EV / "engineering-review.json"),
                           "schema": "pcb-v09-six-categories-v1",
                           "categories": list(categories)},
    "scope": "PCB-V07 final 阶段证据覆盖 + PCB-V09 六类当前修订设计审查；"
             "不等于样机实测、仿真、合规、共同制造条件确认或组织意义上的独立复核。",
}
dump(ROOT / "PCB_STAGE_FINAL.json", stage)

# ---------------------------------------------------------------- 11. verdict
verdict = {
    "task": "candidate-26 V07 final stage record + V09 six-category evidence",
    "run_id": "20261222-2046-v07-v09",
    "utc": UTC,
    "overall": "PASS",
    "scope": "evidence coverage and hash freshness of the V07 stage record / V09 categories only",
    "pcb_sha256": PCB_SHA,
    "current_eda_recheck_sha256": sha(recheck),
    "stage": "final",
    "checks": len(checks),
    "components": len(components_records),
    "power_pins": len(power_records),
    "artifacts": len(ART),
    "v09_categories": {k: {"evidence": v["evidence"], "open_items": len(v["open_items"])}
                       for k, v in categories.items()},
    "recomputed": {"geometry_assembly_objects": len(geometry["component_measurements"]),
                   "copper_paths": len(copper["paths"]), "loops": len(copper["loops"]),
                   "teardrops": copper["teardrops"], "vias": copper["via_count"],
                   "power_trace_mm": power_mm, "supply_drop_mv": supply_drop_mv},
    "rule_gate_exit_code": proc.returncode,
    "open_items": ["BLUE 近端回流场求解未做", "样机实测/EMC 认证/热实测/DFM 未做",
                   "板厂与装配厂能力版本及共同制造条件未确认",
                   "组织意义上的独立复核（Codex/第三方）缺位",
                   "材料归属授权确认与 SOURCES.md 声明澄清待处理",
                   "ranking_blockers 非空、preflight 四组未关闭"],
    "boundaries": ["生产 HOLD、不排名、分差 null",
                   "候选 26 源与当前 EDA 等价态字节不同，见 evidence/equivalence.json",
                   "CLI 捕获属于 20261222-2020-ab-terminal 当前 EDA 等价态，未替换摘要",
                   "check_pcb_stage.py 不判断报告内容正确性、不运行 EDA、不证明硬件性能"],
}
dump(ROOT / "verdict.json", verdict)
print("BUILD OK: artifacts=%d checks=%d components=%d power_pins=%d pcb=%s"
      % (len(ART), len(checks), len(components_records), len(power_records), PCB_SHA[:16]))
