"""Build the P1-1 preflight four-group closure contract and offline evidence.

Reproducible generator. Requires PYTHONPATH=E:/Temp/BoardCraftGeometry for the
geometry toolchain. It only READS the shipped project; every published number is
recomputed here. Output JSON is plain data: the gate itself needs only stdlib.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import sys

W = Path("d:/workplace/workplace_Embedded")
BC = W / "contest/BoardCraft"
FOLDER = BC / "examples/F_Pulse_R2"
EV = FOLDER / "evidence"
PCB = FOLDER / "BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2"
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(BC / "tools"))

from contest_pins import native, records, attrs, load  # noqa: E402


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def emit(name, obj):
    (ROOT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
    print("wrote", name)


def art(rel, base=BC):
    """Local evidence reference with measured SHA-256 (no fabricated digest)."""
    p = base / rel
    return {"path": rel, "sha256": digest(p), "bytes": p.stat().st_size}


def ext(ref, url, source, supports, cannot):
    return {"ref": ref, "url": url, "source": source,
            "supports": supports, "cannot_prove": cannot,
            "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}


# ---------------------------------------------------------------- offline recompute
pre = jload(EV / "preflight.json")
patterns = jload(EV / "patterns.json")
geometry = jload(EV / "geometry.json")
cam = jload(EV / "cam.json")
intent = jload(FOLDER / "intent.json")
bom = jload(FOLDER / "bom.json")
_, board, footprints = native(PCB, "PCB", "FOOTPRINT")
by_ref = {r: i for i, r in attrs(board, "Designator").items()}
cm = geometry["component_measurements"]

# USB1: shell-slot centre to board lower edge, independently recomputed.
edge_poly, = [v for v in records(board, "POLY").values() if v["layerId"] == 11]
path = edge_poly["path"]
bottom_mil = path[1]  # same convention as pulse_preflight.footprint(): edge["path"][1]
usb_i = by_ref["USB1"]
usb_origin = board["COMPONENT", usb_i]
fp_usb = footprints[attrs(board, "Footprint")[usb_i]]
shell = [p for p in records(fp_usb, "PAD").values() if p["num"] == "0"]
shell_y = [p["centerY"] for p in shell]
MM = 0.0254
edge_mm = (usb_origin["y"] - bottom_mil) * MM + min(shell_y) * MM
preflight_edge_mm = pre["patterns_mm"]["USB1"]["edge_mm"]

# LED1: design-side pin/net mapping, rotation, silkscreen presence.
led_origin = board["COMPONENT", by_ref["LED1"]]
led_pins = {k.split(".")[1]: v for k, v in intent["expected_pins"].items()
            if k.startswith("LED1.")}
strings = [v["text"] for v in records(board, "STRING").values()]

# SW1/SW2: net mapping and neighbouring clearance from archived geometry.
sw_pins = {k.split(".")[0]: {} for k in intent["expected_pins"]
           if k.startswith(("SW1.", "SW2."))}
for k, v in intent["expected_pins"].items():
    if k.startswith(("SW1.", "SW2.")):
        ref, pin = k.split(".")
        sw_pins[ref][pin] = v

# C1/C3: tolerance, budget and minimum retention recomputed from material data.
caps = {}
for c in pre["capacitors"]:
    ref = c["ref"]
    nominal = c["nominal_uf"]
    after = round(nominal * 0.90, 2)
    retention = round(100 / after, 2)
    caps[ref] = dict(part=c["part"], rail_v=c["rail_v"], nominal_uf=nominal,
                     after_tolerance_uf=after, budget_uf=c["budget_uf"],
                     minimum_retention_pct=retention,
                     matches_published=(after == c["after_tolerance_uf"]
                                        and retention == c["minimum_retention_pct"]),
                     effective_uf=c["effective_uf"])

offline = {
    "schema": "p1-1-preflight-offline-recheck-v1",
    "kind": "design_recheck",
    "pcb_sha256": digest(PCB),
    "unit": "mm",
    "disclaimer": "设计数据复算，不等于样件、供应商确认、钢网实物或电气实测；不得用于关闭 measurement / physical_sample / supplier_confirmation 类判据。",
    "usb1": {
        "shell_pad_count": len(shell),
        "shell_pad_center_y_mil": sorted(set(shell_y)),
        "component_y_mil": usb_origin["y"],
        "board_bottom_edge_mil": bottom_mil,
        "recomputed_shell_center_to_edge_mm": round(edge_mm, 3),
        "published_preflight_edge_mm": preflight_edge_mm,
        "agrees_with_published": round(edge_mm, 3) == preflight_edge_mm,
        "datasheet_baseline_mm": 2.60,
        "baseline_meaning_confirmed": False,
        "cam_drills": cam["drills"],
        "pattern_audit": {"status": patterns["status"], "pads": patterns["pads"],
                          "differences": patterns["differences"],
                          "checked_refs": list(patterns["checked"]),
                          "uncovered_count": len(patterns["uncovered"]),
                          "blocked": patterns["blocked"],
                          "production_release": patterns["production_release"]},
    },
    "led1": {
        "angle_deg": led_origin["angle"],
        "pin_net_map": led_pins,
        "common_cathode_pins": sorted(p for p, n in led_pins.items() if n == "GND"),
        "silkscreen_text_count": len(strings),
        "silkscreen_font_families": sorted({v["fontFamily"] for v in records(board, "STRING").values()}),
        "pattern_audit_differences": patterns["differences"],
        "steel_stencil_layer_present": any(
            k.lower().startswith(("stencil", "paste", "gtp", "gbp")) for k in cam["hashes"]),
        "text_to_opening_mm": cam["text_to_opening_mm"],
    },
    "sw1_sw2": {
        "pin_net_map": sw_pins,
        "published_row_pitch_mm": 3.75,
        "geometry_tool_gap_mm": {r: cm[r]["tool_gap_mm"] for r in ("SW1", "SW2")},
        "geometry_edge_mm": {r: cm[r]["edge_mm"] for r in ("SW1", "SW2")},
        "neighbor": {r: cm[r]["neighbor"] for r in ("SW1", "SW2")},
    },
    "c1_c3": caps,
    "sources": {k: art("examples/F_Pulse_R2/" + p, BC)
                for k, p in {
                    "preflight": "evidence/preflight.json",
                    "patterns": "evidence/patterns.json",
                    "geometry": "evidence/geometry.json",
                    "cam": "evidence/cam.json",
                    "intent": "intent.json",
                    "bom": "bom.json"}.items()},
}
offline["sources"]["pcb"] = art("examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2", BC)
emit("offline_recheck.json", offline)

# ---------------------------------------------------------------- external sources
external = {
    "schema": "p1-1-preflight-external-sources-v1",
    "disclaimer": "公开检索资料入口登记，不是供应商签署、样件验收或实测数据；仅记录能支持什么与不能证明什么。",
    "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "queries": [
        {"query": "TYPE-C-31-M-17 韩国韩荣 USB-C 6P 规格书 2.60 板边 插合深度 槽心",
         "method": "WebSearch lite", "results": 6},
        {"query": "Samsung CL21A475KAQNNNE CL21A106KAYNNNE DC bias capacitance characteristic 0805 X5R",
         "method": "WebSearch lite", "results": 6}],
    "entries": [
        ext("USB-FACTORY-DRAWING-OCR",
            "http://hroparts.com/item/filedown.asp?Ext=pdf&fname=3&id=4928",
            "韩荣 HRO TYPE-C-3-1-M-17 厂家图纸 OCR 文本（搜索结果正文）",
            "同图出现 PCB EDGE、8.64、1.70、2.60、3.80、1.10、4*0.60、4*1.20、5.50，以及 2.60±0.1、3.80±0.1、2-0.80±0.05、3.27±0.005 等带公差尺寸；可证明图纸确有 2.60 基线且存在 PCB EDGE 标注。",
            "OCR 丢失尺寸箭头对应关系，无法判定 2.60 是槽心到板边、插合深度还是焊盘节距；不能证明镀后成品槽宽、插合深度及焊脚覆盖。WebFetch 取该 PDF 原文失败，未重试、未绕过。"),
        ext("USB-JLC-PART", "https://jlcpcb.com/partdetail/C283540",
            "嘉立创 C283540 器件页",
            "确认料号 TYPE-C-31-M-17 / Korean Hroparts Elec / 6P / SMD 卧贴 / 体长 6.8 mm / 5A / 20V 与 BOM 一致。",
            "不含 PCB 板边基准、插合深度或成品槽宽定义。"),
        ext("SAMSUNG-CL21A106KAYNNN",
            "https://product.samsungsem.com/mlcc/CL21A106KAYNNN.do",
            "Samsung Electro-Mechanics 官方 MLCC 产品页",
            "确认 CL21A106KAYNNNE 属该型号族；10.0 µF / ±10% / 25 Vdc / X5R(-55~+85) / 0805(2012)；官方列有 DC Bias Characteristics（LCR meter, 1kHz, 1Vrms）、Bias TCC Characteristics（1kHz, 1Vrms, 12.5Vdc）、Temperature Characteristics of Capacitance 图表。",
            "页面图表为交互/图像数据，未取得逐点曲线数值；不能据此填 effective_uf 或证明最差工况 ≥1 µF、启动与负载阶跃。"),
        ext("SAMSUNG-CL21A475KAQNNNE", "https://www.element14.cn/samsung-electro-mechanics/cl21a475kaqnnne/cap-4-7uf-25v-mlcc-0805/dp/3013462",
            "element14 CL21A475KAQNNNE 产品页",
            "确认 4.7 µF / ±10% / 25 V / X5R / 0805 与 BOM 及 preflight 材料属性一致。",
            "不含 DC bias 降容曲线；第三方经销页不可替代厂家特性数据。"),
    ],
    "failures": [
        {"tool": "WebFetch", "url": "http://hroparts.com/item/filedown.asp?Ext=pdf&fname=3&id=4928",
         "error": "fetch failed", "handling": "不重试、不换 shell、不绕过；仅使用已取得的搜索结果正文"}],
}
emit("external_sources.json", external)

# ---------------------------------------------------------------- closure contract
def crit(cid, criterion, etype, owner, status, evidence, acceptance, remaining):
    return {"id": cid, "criterion": criterion, "evidence_type": etype, "owner": owner,
            "status": status, "evidence": evidence, "acceptance_test": acceptance,
            "remaining": remaining}


groups = {
    "USB1": {
        "title": "USB-C 插合深度", "refs": ["USB1"], "source": "usb",
        "criteria": [
            crit("U1", "确认厂家图纸 2.60 mm 基线的定义（是否指板边、对应哪个尺寸箭头）",
                 "supplier_confirmation", "连接器供应商 / 厂家 AE", "partial",
                 [ext("USB-FACTORY-DRAWING-OCR",
                      "http://hroparts.com/item/filedown.asp?Ext=pdf&fname=3&id=4928",
                      "韩荣厂家图纸 OCR 文本",
                      "同图出现 PCB EDGE 与 2.60±0.1、3.80±0.1", "OCR 无尺寸箭头对应关系，不能证明 2.60 含义")],
                 "供应商书面回复或原版图纸高清页，明确 2.60 的基准线与公差带；回复需留原件 SHA-256 与日期。",
                 "需供应商/厂家书面确认 2.60 的定义；WebFetch 取原图失败未绕过。"),
            crit("U2", "确认电镀后成品槽宽与 0.50 mm 钻刀 / 0.70 mm 刀程的关系",
                 "supplier_confirmation", "PCB 板厂 / 连接器供应商", "blocked",
                 [], "板厂书面成品槽宽公差 + 连接器厂家插合配合尺寸，二者可比；留原件与 SHA-256。",
                 "需板厂成品槽宽公差与厂家配合尺寸，二者都缺。"),
            crit("U3", "确认插合深度、接口本体外伸量与外壳/装配干涉",
                 "physical_sample", "样件装配 / 结构实测", "blocked",
                 [], "1:1 样件或 3D 配合件实测记录（含测量工具、条件、原始数据与误差），并与 1.862 mm 槽心距对照。",
                 "无样件、无实测记录；设计侧复算的 1.862 mm 不能替代。"),
            crit("U4a", "推荐焊盘与槽孔 CAD 标称值一致性（设计侧）",
                 "design_recheck", "设计方", "closed",
                 [art("examples/F_Pulse_R2/evidence/patterns.json", BC),
                  art("examples/F_Pulse_R2/evidence/preflight.json", BC),
                  art("runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/offline_recheck.json", W)],
                 "patterns.json status=matched、pads=24、differences=0、blocked 空；preflight.json USB1 各行 outside=false；offline_recheck USB1 槽心距与发布值一致。",
                 "无（设计侧已闭环；实物焊脚覆盖见 U4b）。"),
            crit("U4b", "实物焊脚覆盖与焊端重叠量",
                 "physical_sample", "样件装配 / 贴片厂", "blocked", [],
                 "1:1 贴装图 + 样件焊端重叠测量记录，含工具与误差。",
                 "无 1:1 贴装图与样件测量；0.05 mm 节距差本身不能判定不可焊。"),
        ]},
    "LED1": {
        "title": "RGB 亮度与钢网", "refs": ["LED1"], "source": "rgb",
        "criteria": [
            crit("L1", "极性、贴片方向与脚网映射的设计侧自洽",
                 "design_recheck", "设计方", "closed",
                 [art("examples/F_Pulse_R2/intent.json", BC),
                  art("runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/offline_recheck.json", W),
                  art("examples/F_Pulse_R2/evidence/patterns.json", BC)],
                 "intent.json LED1.1-3 为 GND（公共阴极）、LED1.4-6 为 G/R/B 与 R6/R7/R8 对应；offline_recheck 记录 angle=180 与 Arial 丝印；patterns.json differences=0。",
                 "无（仅设计侧；实物极性方向见 L2）。"),
            crit("L2", "钢网开口与实物极性方向复核",
                 "assembly_document", "贴片厂 / 钢网厂", "blocked", [],
                 "钢网开口图（含层名、开口尺寸与缩减率）+ 首件贴片极性照片，逐垫与 LED1 六垫对应；留文件 SHA-256。",
                 "当前 cam.json 无钢网层；无钢网图、无首件照片。"),
            crit("L3", "3.3 V / 560 Ω 条件下三色电流与可辨识性",
                 "measurement", "样机实测", "blocked", [],
                 "实测记录：三路电流、照度或目视可辨识性判定，注明 3.37 V / 554 Ω 工况、仪器、条件、原始数据与误差；第 4 页 20 mA 工况不得作为替代。",
                 "无样机实测记录；设计侧 6.1 mA 估算不能替代。"),
            crit("L4", "六垫几何与 C2843868 第 9 页一致",
                 "design_recheck", "设计方", "closed",
                 [art("examples/F_Pulse_R2/evidence/patterns.json", BC),
                  art("examples/F_Pulse_R2/evidence/preflight.json", BC)],
                 "preflight.json LED1 六行 actual==target（1.30×1.20 单垫、5.70×4.60 外包络、行距 1.70）；patterns.json differences=0。",
                 "无（设计侧已闭环）。"),
        ]},
    "SW1_SW2": {
        "title": "按键装配", "refs": ["SW1", "SW2"], "source": "key",
        "criteria": [
            crit("S1", "3.75 mm 行距与 C318884 第 1 页一致",
                 "design_recheck", "设计方", "closed",
                 [art("examples/F_Pulse_R2/evidence/preflight.json", BC),
                  art("examples/F_Pulse_R2/evidence/patterns.json", BC)],
                 "preflight.json SW1/SW2 六行 actual==target（纵距 3.75、外包络 7.00×4.50）；patterns.json differences=0。",
                 "无（设计侧已闭环）。"),
            crit("S2", "1:1 贴装图与样件复核焊端重叠、按压空间及实际触点方向",
                 "physical_sample", "样件装配 / 贴片厂", "blocked", [],
                 "1:1 贴装图 + 样件记录：焊端重叠量、按压行程空间、A/B 与 C/D 常通方向核对（DESIGN.md 第 28 行依据），含工具与误差。",
                 "无 1:1 贴装图、无样件与按压空间测量。"),
            crit("S3", "器件净距与板边可达性（设计侧）",
                 "design_recheck", "设计方", "closed",
                 [art("examples/F_Pulse_R2/evidence/geometry.json", BC),
                  art("runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/offline_recheck.json", W)],
                 "geometry.json component_measurements 的 SW1/SW2 tool_gap_mm 与 edge_mm 非空且 ≥0.70 mm 目标；offline_recheck 复述同值。",
                 "无（设计侧已闭环；实物装配可达性见 S2）。"),
        ]},
    "C1_C3": {
        "title": "稳压器有效电容", "refs": ["C1", "C3"], "source": "ldo",
        "criteria": [
            crit("C1a", "料号、公差、1 µF 预算与最小保持率复算",
                 "design_recheck", "设计方", "closed",
                 [art("examples/F_Pulse_R2/evidence/preflight.json", BC),
                  art("runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/offline_recheck.json", W),
                  art("examples/F_Pulse_R2/purchase.csv", BC)],
                 "offline_recheck 由 nominal_uf×0.90 与 100/after_tolerance 复算 4.23 µF/23.64% 与 9.00 µF/11.11%，matches_published=true；purchase.csv 料号 CL21A475KAQNNNE / CL21A106KAYNNNE 一致。",
                 "无（设计侧已闭环；effective_uf 仍为空）。"),
            crit("C1b", "补齐准确料号的偏压、温度与老化降容曲线",
                 "datasheet", "器件厂家 / 采购", "partial",
                 [ext("SAMSUNG-CL21A106KAYNNN",
                      "https://product.samsungsem.com/mlcc/CL21A106KAYNNN.do",
                      "Samsung 官方 MLCC 产品页",
                      "确认 DC Bias / Bias TCC / TCC 图表存在及测量条件（1kHz, 1Vrms；Bias TCC 12.5Vdc）", "未取得逐点曲线数值，不能填 effective_uf"),
                  ext("SAMSUNG-CL21A475KAQNNNE",
                      "https://www.element14.cn/samsung-electro-mechanics/cl21a475kaqnnne/cap-4-7uf-25v-mlcc-0805/dp/3013462",
                      "element14 产品页", "确认 4.7 µF 规格", "不含降容曲线")],
                 "取得两个精确料号的厂家 DC Bias / TCC / 老化特性逐点数据（或 PDF 原件 + SHA-256 + 页码），能插算出 5.25 V / 3.37 V 偏压点。",
                 "已定位官方图表入口与测量条件，但缺逐点曲线数值；C1 料号官方页未直接命中。"),
            crit("C1c", "验证最差工况有效容量 ≥1 µF",
                 "measurement", "样机 / 器件实测", "blocked", [],
                 "在 5.25 V（C1）与 3.37 V（C3）偏压、温度与老化组合下测得有效容量，或由 C1b 曲线可追溯插算并注明误差；不得填推定值。",
                 "无偏压曲线数值、无实测；preflight.json effective_uf 保持 null。"),
            crit("C1d", "启动与负载阶跃验证",
                 "measurement", "样机实测", "blocked", [],
                 "上电启动波形与负载阶跃记录（3V3 跌落、恢复时间、过冲），注明负载条件、仪器与原始数据。",
                 "无样机、无波形记录。"),
        ]},
}

all_crit = [c for g in groups.values() for c in g["criteria"]]
status_counts = {s: sum(c["status"] == s for c in all_crit)
                 for s in ("closed", "partial", "blocked")}

closure = {
    "schema": "p1-1-preflight-four-groups-v1",
    "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "task": "P0.4 / P1-1 preflight 四组收敛",
    "scope_disclaimer": "本契约把四组待办收敛为可判定验收作业单并登记已闭环的设计侧复核；不等于样件验收、供应商签署、钢网实物、电气实测或投产授权；不改写 preflight.json 与生产状态。",
    "project": pre["project"], "revision": pre["revision"],
    "binding": {
        "preflight_json": art("examples/F_Pulse_R2/evidence/preflight.json", BC),
        "pcb": art("examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2", BC),
        "offline_recheck": art("runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/offline_recheck.json", W),
        "external_sources": art("runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/external_sources.json", W),
        "pcb_sha256": digest(PCB),
        "preflight_pcb_sha256": pre["pcb_sha256"],
        "pcb_binding_agrees": digest(PCB) == pre["pcb_sha256"],
        "preflight_production_release": pre["production_release"],
        "preflight_hardware_tested": pre["hardware_tested"],
    },
    "evidence_types": {
        "design_recheck": "从当前原生 PCB 与归档证据可复算的设计侧判据，可离线闭环",
        "datasheet": "厂家资料/曲线，需有可追溯出处与页码或 SHA-256",
        "supplier_confirmation": "供应商/板厂书面确认，需签署方、日期、原件 SHA-256",
        "assembly_document": "钢网/贴装文件与首件记录，需文件 SHA-256",
        "physical_sample": "1:1 贴装图与样件测量，需工具、条件、原始数据与误差",
        "measurement": "电气/结构实测，需仪器、条件、原始数据与误差",
    },
    "high_trust_types": ["supplier_confirmation", "assembly_document", "physical_sample", "measurement"],
    "attestation_required_for_high_trust_closed": True,
    "groups": groups,
    "criteria_count": len(all_crit),
    "status_counts": status_counts,
    "gate_contract": {
        "command": "python tools/pulse_preflight.py --r2 --require-ready",
        "expected_exit_now": 2,
        "exit_0_requires": "所有 criteria 的 status=closed，且 high_trust 类均带 attestation；随后由提交人正式改写 preflight.json 的 production_release/status 并重放 --require-ready。",
        "forbidden_shortcuts": [
            "不得把 design_recheck 结果当作 measurement / physical_sample / supplier_confirmation 的证据",
            "不得在无实测记录时置 hardware_tested=true 或 production_release=true",
            "不得用 datasheet 图表入口替代逐点曲线数值填 effective_uf",
            "不得把 status=partial 写成 closed 以降低阻塞数",
        ],
    },
    "external_inputs_required": [
        {"owner": "连接器供应商 / 厂家 AE", "item": "2.60 mm 基线定义与公差带、配合尺寸、推荐插合深度", "for": ["U1", "U3"]},
        {"owner": "PCB 板厂", "item": "镀后成品槽宽公差与阻焊/钢网能力版本", "for": ["U2", "L2"]},
        {"owner": "贴片厂 / 钢网厂", "item": "钢网开口图、1:1 贴装图、首件贴片极性照片", "for": ["L2", "U4b", "S2"]},
        {"owner": "样件装配 / 结构", "item": "插合深度、本体外伸、焊端重叠、按压空间与触点方向实测记录", "for": ["U3", "U4b", "S2"]},
        {"owner": "样机实测", "item": "3.3 V/560 Ω 三色电流与可辨识性；最差工况有效容量；启动与负载阶跃波形", "for": ["L3", "C1c", "C1d"]},
        {"owner": "器件厂家 / 采购", "item": "两个精确料号的 DC Bias / TCC / 老化逐点曲线或 PDF 原件 + 页码 + SHA-256", "for": ["C1b", "C1c"]},
    ],
    "boundaries": [
        "未改 preflight.json、bom.json、purchase.csv、工程 PCB 与工具源码；新增证据均为追加。",
        "WebFetch 取厂家 PDF 原文失败，未重试、未换 shell 或脚本、未改安全策略。",
        "设计侧复算与公开资料入口不构成共同制造条件；共同制造条件仍需板厂/装配厂能力版本与双方确认。",
        "本轮不排名、不计算分差、不放行生产；组织意义上的独立复核仍缺位。",
    ],
}
emit("preflight_closure.json", closure)
print("criteria", len(all_crit), status_counts)
