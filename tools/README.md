# BoardCraft 绘制能力工具（tools/）

`design_checks.py` 把现有教学/实战工程暴露过的真实短板固化为可运行检查。全部离线、纯标准库，不修改工程，只做检查与留证。

## 四项能力

| 能力 | 函数 | 针对的真实短板 | 严重度 |
|---|---|---|---|
| 封装/引脚映射校验 | `footprint_pin_map()` | LED 教学工程曾靠人工发现 6 处符号—焊盘关联错误、重复网名 | 缺脚/网表越界=error；封装多脚=warn（可能 NC，需人工确认） |
| 网名/端点/转角规则 | `net_endpoint_check()` | STM32 工程端点不在 10 网格、flag 过密、网名端点重合导致全局短接；90° 转角 | 非网格/不同网端点重合=error；90° 转角=warn |
| PCB-V07/V08 证据 | `pcb_stage_evidence()` | 规则门禁与 EDA DRC 是两个独立验收，曾存在只跑其一的风险 | 门禁或 DRC 未过、修订不一致、缺逐脚供电/回地证据=issue |
| step-capture 清单 | `build_manifest()` / `write_manifest()` | 旧 GIF 只有 8–12 帧"逐段回放"，非真实连续过程 | 缺任一帧 `complete=false`，帧哈希+字节数落盘 |

## 用法示例

```python
from tools.design_checks import (
    footprint_pin_map, net_endpoint_check, pcb_stage_evidence,
    CaptureStep, build_manifest, write_manifest,
)

# ① 引脚映射（数据从 EDA 符号/封装/网表导出，不臆造）
r = footprint_pin_map(
    symbol_pins={"U1": {"1", "2", "3"}},
    footprint_pads={"U1": {"1", "2", "3"}},
    netlist_pins={"U1": {"1": "3V3", "2": "GND", "3": "SWDIO"}},
)
assert r.ok, r.to_dict()

# ② 端点规则
r = net_endpoint_check(
    endpoints=[{"net": "3V3", "x": 100, "y": 100}, {"net": "GND", "x": 120, "y": 100}],
    segments=[{"net": "SIG", "points": [(0, 0), (10, 0), (10, 10)]}],  # 90° -> warn
    grid=10,
)

# ③ PCB 阶段门禁（规则门禁与 EDA DRC 分别传入，修订必须一致）
r = pcb_stage_evidence(
    rule_gate={"passed": True, "revision": "R1"},
    eda_drc={"passed": True, "errors": 0, "shorts": 0, "revision": "R1"},
    power_pins=[{"pin": "U1.1", "net": "3V3", "connected": True, "evidence": "..."}],
    return_paths=[{"net": "GND", "ok": True, "evidence": "..."}],
)

# ④ 录制清单（每步真实截图落 frames/）
steps = [CaptureStep(1, "schematic", "place U1", "s1.png")]
m = build_manifest(steps, "demo", Path("frames"), "demo.gif")
assert m["complete"]
write_manifest(m, Path("frames/frames_manifest.json"))
```

## 与 boardcraft 规则的关系

这些函数不替代规则，而是把规则里**可机械判定的部分**自动化：SCH-01~34 的焊盘映射与网名端点、PCB-G06/R07/R11 的过孔/转角/线宽、PCB-V07/V08 的证据分离。不可机械判定的部分（封装 3D 是否匹配实物、电容偏压有效值、装配空间是否真的够手焊）仍按 boardcraft 原文由工程审查完成，工具不宣称覆盖。

## 测试

```bash
python -m unittest tests.test_design_capabilities -v   # 14 tests OK
```
