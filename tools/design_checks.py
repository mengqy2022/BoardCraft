#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BoardCraft 绘制能力工具集（离线可运行，无需 EDA 在线）。

五项能力，全部针对现有教学/实战工程暴露过的真实短板：
  1. footprint_pin_map  封装/引脚映射一致性校验（符号脚号 ↔ 封装焊盘 ↔ 网表）
  2. net_endpoint_check网名/端点/转角规则脚本化（10 网格、网名合并、90° 转角）
  3. pcb_stage_evidence PCB-V07/V08 证据自动化（装配/逐脚供电/回地/门禁+DRC分离）
  4. step_capture      录制帧清单工具（每步操作→真实画布截图→manifest→GIF 输入）
  5. layout_clearance  布局实体碰撞 + 最小布线通道 + 板框边距校验（布局先行）

设计原则：
- 输入是结构化 JSON/CSV 或 EDA 导出的网表/坐标，不臆造工程状态。
- 只做"检查与留证"，不修改工程；失败项明确列出，不静默通过。
- 与 existing tests 同风格：纯标准库，unittest 可测。
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Iterable


# ---------------------------------------------------------------------------
# 1. 封装 / 引脚映射一致性校验
# 背景：LED 教学工程曾靠人工发现 6 处符号-焊盘关联错误、重复网名与标准化警告。
# ---------------------------------------------------------------------------
@dataclass
class PinMapIssue:
    severity: str          # error / warn
    component: str
    pin: str
    detail: str

@dataclass
class PinMapReport:
    components: int = 0
    symbols_checked: int = 0
    footprints_checked: int = 0
    issues: list[PinMapIssue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not any(i.severity == "error" for i in self.issues)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["ok"] = self.ok
        return d


def footprint_pin_map(
    symbol_pins: dict[str, set[str]],
    footprint_pads: dict[str, set[str]],
    netlist_pins: dict[str, dict[str, str]] | None = None,
) -> PinMapReport:
    """校验符号引脚、封装焊盘、网表三者一致性。

    symbol_pins:    {位号: {脚号, ...}}  —— 从符号库/EDA 符号读取
    footprints:     {位号: {焊盘号,...}}  —— 从封装库/EDA 焊盘读取
    netlist_pins:   {位号: {脚号: 网名}}（可选），用于核对网表脚号不越界
    """
    report = PinMapReport()
    comps = set(symbol_pins) | set(footprint_pads) | set(netlist_pins or {})
    report.components = len(comps)
    report.symbols_checked = len(symbol_pins)
    report.footprints_checked = len(footprint_pads)

    for ref in sorted(comps):
        sp = symbol_pins.get(ref)
        fp = footprint_pads.get(ref)
        if sp is None and fp is not None:
            report.issues.append(PinMapIssue("error", ref, "-", "符号引脚缺失，但封装存在"))
            continue
        if fp is None and sp is not None:
            report.issues.append(PinMapIssue("error", ref, "-", "封装焊盘缺失，但符号存在"))
            continue
        if sp is None or fp is None:
            continue
        missing_in_fp = sp - fp
        extra_in_fp = fp - sp
        for pin in sorted(missing_in_fp):
            report.issues.append(PinMapIssue("error", ref, pin, "符号有此脚，封装无对应焊盘"))
        for pad in sorted(extra_in_fp):
            report.issues.append(PinMapIssue("warn", ref, pad, "封装有此焊盘，符号未用（可能是 NC 或机械脚，需人工确认）"))
        nl = (netlist_pins or {}).get(ref)
        if nl is not None:
            for pin in sorted(set(nl) - sp):
                report.issues.append(PinMapIssue("error", ref, pin, "网表脚号不在符号引脚集合内"))
    return report


# ---------------------------------------------------------------------------
# 2. 网名 / 端点 / 转角规则脚本化
# 背景：STM32 工程曾因端点不在 10 网格、flag 过密、网名端点重合导致全局短接。
# ---------------------------------------------------------------------------
@dataclass
class EndpointIssue:
    severity: str
    item: str
    detail: str

@dataclass
class EndpointReport:
    grid: int
    checked: int = 0
    issues: list[EndpointIssue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not any(i.severity == "error" for i in self.issues)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self); d["ok"] = self.ok; return d


def net_endpoint_check(
    endpoints: list[dict[str, Any]],
    segments: list[dict[str, Any]] | None = None,
    grid: int = 10,
    min_sep: float = 0.0,
) -> EndpointReport:
    """检查端点网格对齐、不同网名端点间距、导线转角。

    endpoints: [{"net":网名, "x":数值, "y":数值, "ref":可选标识}]
    segments:  [{"net":网名, "points":[(x,y),...]}] 用于 90° 转角检测
    min_sep:   不同网名端点最小间距（0 表示仅查完全重合）
    """
    rep = EndpointReport(grid=grid)
    rep.checked = len(endpoints)

    for ep in endpoints:
        x, y = float(ep["x"]), float(ep["y"])
        if not is_on_grid(x, grid) or not is_on_grid(y, grid):
            rep.issues.append(EndpointIssue("error", f"{ep.get('net','?')}/{ep.get('ref','?')}",
                                            f"端点 ({x:g},{y:g}) 不在 {grid} 网格上"))

    for i in range(len(endpoints)):
        for j in range(i + 1, len(endpoints)):
            a, b = endpoints[i], endpoints[j]
            if a.get("net") == b.get("net"):
                continue
            d = math.hypot(float(a["x"]) - float(b["x"]), float(a["y"]) - float(b["y"]))
            if d <= min_sep:
                rep.issues.append(EndpointIssue("error", f"{a.get('net')} vs {b.get('net')}",
                                                f"不同网名端点间距 {d:g} ≤ {min_sep:g}，会被合并造成短接"))

    for seg in segments or []:
        pts = seg.get("points", [])
        for k in range(1, len(pts) - 1):
            if is_right_angle(pts[k - 1], pts[k], pts[k + 1]):
                rep.issues.append(EndpointIssue("warn", f"net={seg.get('net','?')}",
                                                f"顶点 {pts[k]} 为 90° 转角（应为 45°）"))
    return rep


def is_on_grid(value: float, grid: int, tol: float = 1e-9) -> bool:
    return abs(round(value / grid) * grid - value) <= tol


def is_right_angle(p0, p1, p2) -> bool:
    """判定 p0→p1→p2 是否构成非过孔 90° 连接（轴对齐两条正交线段）。"""
    x0, y0 = p0; x1, y1 = p1; x2, y2 = p2
    a = (x1 - x0, y1 - y0); b = (x2 - x1, y2 - y1)
    if a == (0, 0) or b == (0, 0):
        return False
    return a[0] * b[0] + a[1] * b[1] == 0


# ---------------------------------------------------------------------------
# 3. PCB-V07/V08 证据自动化
# 背景：规则门禁与 EDA DRC 是两项独立验收，不得互相替代；逐脚供电/回地需证据。
# ---------------------------------------------------------------------------
@dataclass
class StageGateIssue:
    gate: str
    detail: str

@dataclass
class StageGateReport:
    checks: list[str] = field(default_factory=list)
    issues: list[StageGateIssue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self); d["ok"] = self.ok; return d


def pcb_stage_evidence(
    rule_gate: dict[str, Any],
    eda_drc: dict[str, Any],
    power_pins: Iterable[dict[str, Any]],
    return_paths: Iterable[dict[str, Any]] | None = None,
    assembly: dict[str, Any] | None = None,
) -> StageGateReport:
    """生成 PCB-V07/V08 分离留证报告。

    rule_gate: 规则门禁结果，至少含 {'passed': bool, 'revision': str}
    eda_drc:   当前修订 EDA DRC，至少含 {'passed': bool, 'errors': int, 'shorts': int, 'revision': str}
    power_pins: 逐电源脚列表，每项 {'pin': str, 'net': str, 'connected': bool, 'evidence': str}
    return_paths: 完整回地列表，每项 {'net': str, 'ok': bool, 'evidence': str}
    assembly:  PCB-V07 装配检查 {'all_components_checked': bool, 'evidence': str}
    """
    rep = StageGateReport()
    rep.checks.append("PCB-V08 规则门禁（独立）")
    rep.checks.append("PCB-V08 当前修订 EDA DRC（独立）")
    rep.checks.append("PCB-V07 逐电源脚供电")
    rep.checks.append("PCB-V07 完整回地")

    if not rule_gate.get("passed", False):
        rep.issues.append(StageGateIssue("PCB-V08-rule-gate", "规则门禁未通过"))
    if not eda_drc.get("passed", False):
        rep.issues.append(StageGateIssue("PCB-V08-eda-drc", "EDA DRC 未通过"))
    if rule_gate.get("revision") != eda_drc.get("revision"):
        rep.issues.append(StageGateIssue("PCB-V08-revision",
                          "规则门禁与 DRC 的板上修订不一致，二者不能互相替代"))
    if eda_drc.get("errors", 0) or eda_drc.get("shorts", 0):
        rep.issues.append(StageGateIssue("PCB-V08-eda-drc",
                          f"DRC errors={eda_drc.get('errors')} shorts={eda_drc.get('shorts')} 非零"))

    for p in power_pins:
        if not p.get("connected", False) or not p.get("evidence"):
            rep.issues.append(StageGateIssue("PCB-V07-power",
                              f"电源脚 {p.get('pin','?')}/{p.get('net','?')} 缺连接或缺证据"))
    for rp in return_paths or []:
        if not rp.get("ok", False) or not rp.get("evidence"):
            rep.issues.append(StageGateIssue("PCB-V07-return",
                              f"回地 {rp.get('net','?')} 不完整或缺证据"))
    if assembly is not None and not assembly.get("all_components_checked", False):
        rep.issues.append(StageGateIssue("PCB-V07-assembly", "装配空间未逐器件检查"))
    return rep


# ---------------------------------------------------------------------------
# 4. step-capture 录制清单工具
# 背景：现有示例 GIF 只有 8~12 帧"逐段回放"，非真实连续过程；需要每步真实截图+清单。
# ---------------------------------------------------------------------------
@dataclass
class CaptureStep:
    seq: int
    phase: str            # schematic / pcb / overview
    action: str
    screenshot: str       # 相对 frames/ 的文件名
    snapshot_hash: str = ""
    timestamp: str = ""


def build_manifest(
    steps: list[CaptureStep],
    project: str,
    frames_dir: Path,
    gif_out: str,
    notes: str = "",
) -> dict[str, Any]:
    """生成帧清单，校验每帧文件真实存在，并计算截图哈希。

    steps 中的 screenshot 必须在 frames_dir 下真实存在，否则该步标记 missing。
    """
    entries = []
    missing = []
    for s in steps:
        p = frames_dir / s.screenshot
        rec = asdict(s)
        if p.exists():
            rec["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
            rec["bytes"] = p.stat().st_size
        else:
            rec["sha256"] = ""
            rec["bytes"] = 0
            missing.append(s.screenshot)
        entries.append(rec)
    return {
        "tool": "step-capture",
        "version": "1.0.0",
        "project": project,
        "frames_dir": str(frames_dir),
        "gif_out": gif_out,
        "step_count": len(steps),
        "missing_frames": missing,
        "complete": not missing,
        "notes": notes,
        "steps": entries,
    }


def write_manifest(manifest: dict[str, Any], out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


# ---------------------------------------------------------------------------
# 5. 布局实体碰撞 + 最小布线通道 + 板框边距
# 背景：例子 B 首轮布局把 Y1 晶振与 C5/C6 负载电容实体叠在一起、C8 贴住 U2，
#       且只按"焊盘能不能连上"布件，未给走线留通道，导致后续布线 155 处间距冲突。
#       本能力把"布局先行、为布线预留最小距离"变成可机械判定的门禁。
# ---------------------------------------------------------------------------
@dataclass
class ClearanceIssue:
    kind: str             # OVERLAP / TIGHT / BOARD
    a: str
    b: str                # BOARD 类违规时 a == b
    gap: float
    detail: str

@dataclass
class ClearanceReport:
    components: int = 0
    issues: list[ClearanceIssue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues

    @property
    def overlaps(self) -> list[ClearanceIssue]:
        return [i for i in self.issues if i.kind == "OVERLAP"]

    def to_dict(self) -> dict[str, Any]:
        return {
            "tool": "layout-clearance",
            "version": "1.0.0",
            "components": self.components,
            "ok": self.ok,
            "overlap_count": len(self.overlaps),
            "issue_count": len(self.issues),
            "issues": [asdict(i) for i in self.issues],
        }


# 常见封装的实体半宽/半高（mil）。按封装本体尺寸取保守值，不含焊盘外伸。
DEFAULT_BODY_HALF: dict[str, tuple[float, float]] = {
    "C0603": (35.0, 18.0), "R0402": (22.0, 14.0), "R0603": (36.0, 18.0),
    "HDR-TH_2P-P2.54-V-M-1": (65.0, 55.0),
    "SW-SMD_4P-L5.1-W5.1-P3.70-LS6.5-TL_H1.5": (125.0, 82.0),
    "LQFP-48_L7.0-W7.0-P0.50-LS9.0-BL": (180.0, 180.0),
    "SOT-223-3_L6.5-W3.4-P2.30-LS7.0-BR": (125.0, 100.0),
    "SOP-16_L10.0-W3.9-P1.27-LS6.0-BL": (185.0, 125.0),
    "CRYSTAL-SMD_L11.4-W4.7-LS12.7": (225.0, 95.0),
}


def layout_clearance(
    layout: dict[str, tuple[float, float, str] | list],
    *,
    body_half: dict[str, tuple[float, float]] | None = None,
    channel: float = 40.0,
    margin: float = 8.0,
    board: tuple[float, float, float, float] = (100.0, 2300.0, -1500.0, -100.0),
    board_margin: float = 30.0,
) -> ClearanceReport:
    """校验布局：实体不重叠、异件之间留出布线通道、器件在板框内并留边距。

    layout: {参考位号: (x, y, 封装名)}，单位 mil。
    channel: 两器件实体盒之间要求的最小间距（默认 40mil，可容纳 10mil 线宽+两侧间距）。
    board:   (xmin, xmax, ymin, ymax)。
    """
    halves = dict(DEFAULT_BODY_HALF)
    if body_half:
        halves.update(body_half)
    boxes: dict[str, tuple[float, float, float, float]] = {}
    report = ClearanceReport(components=len(layout))
    for ref, item in layout.items():
        x, y, fp = item
        if fp not in halves:
            report.issues.append(ClearanceIssue("BOARD", ref, ref, 0.0,
                                                f"未知封装实体尺寸: {fp}"))
            continue
        hw, hh = halves[fp]
        boxes[ref] = (x - hw - margin, x + hw + margin, y - hh - margin, y + hh + margin)

    for ref, (x1, x2, y1, y2) in boxes.items():
        if (x1 < board[0] + board_margin or x2 > board[1] - board_margin
                or y1 < board[2] + board_margin or y2 > board[3] - board_margin):
            report.issues.append(ClearanceIssue(
                "BOARD", ref, ref, 0.0,
                f"实体盒超出板框边距 x[{x1:.1f},{x2:.1f}] y[{y1:.1f},{y2:.1f}]"))

    refs = sorted(boxes)
    for i, a in enumerate(refs):
        ax1, ax2, ay1, ay2 = boxes[a]
        for b in refs[i + 1:]:
            bx1, bx2, by1, by2 = boxes[b]
            dx = max(0.0, max(ax1 - bx2, bx1 - ax2))
            dy = max(0.0, max(ay1 - by2, by1 - ay2))
            overlap = ax1 < bx2 and bx1 < ax2 and ay1 < by2 and by1 < ay2
            gap = math.hypot(dx, dy)
            if overlap:
                report.issues.append(ClearanceIssue("OVERLAP", a, b, -gap, "实体盒重叠"))
            elif gap < channel:
                report.issues.append(ClearanceIssue(
                    "TIGHT", a, b, round(gap, 2), f"布线通道不足 {gap:.1f} < {channel:.0f}"))
    return report
