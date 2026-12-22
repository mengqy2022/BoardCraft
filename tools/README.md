# BoardCraft 绘制能力工具（tools/）

## 原生工程与跨板验证

- `python tools/quality.py --check` 复算[PCB 质量评估](../review/quality.html)。单板或双板复查见[计分与使用说明](../docs/PCB质量评估.md)。支持工程外新目录、CLI 专业版副本、底层 Gerber 与网格敏感性筛查。

- `python tools/electrical.py --check` 复算[五份电气报告](../review/electrical-suite.html)，需要 Shapely 2.x、SciPy 和 Pillow。使用 `python tools/electrical.py 工程目录 --out ../新报告` 检查自己的工程。[单工程实查、并发负载、有效容量与地铜模型说明](../docs/跨工程电气评审.md)。

- `python tools/b_electrical.py --check` 复核 [B R2 电气模型](../examples/B_STM32_R2/ELECTRICAL.md)，`--write` 仅更新派生数据。真实副本检查用 `python tools/live_transfer.py --b-r2 --out ../B-live.json`。

- `python tools/handoff.py ../Boards.zip` 调用专业版 CLI 核对五份工程，通过后写出 ZIP 和同名 JSON。请为两个输出选用新文件名。
- `python tools/b_revision.py --check` 从原 B、试布及 R2 复算指定焊盘绕行、晶体参考铜与 [B R2 板级证据](../examples/B_STM32_R2/README.md)。
- `python tools/package_pulse.py --native ../Native.zip` 离线生成五工程包。用 `python tools/live_native.py ../Native.zip --out ../live.json` 核对解压文件并实际打开工程。须安装嘉立创专业版 CLI。
- `python tools/package_pulse.py --transfer ../Review.zip` 生成 A、B 两版与 Pulse 两版的评审包。用 `python tools/transfer.py --check` 离线复核归档。见[验证范围](../docs/跨板验证.md)。

## 故障实验室

运行 `python tools/pulse_lab.py --check`，从 R1、R2 和工程约束核对 6 个场景、18 种输入与恢复结果。仅经复核后使用 `--write` 重建 `review/lab-data.js`。[判据、命令与边界](../docs/故障实验室.md)列出每个实验的预期输出。完整仓库可用 `python tools/record_lab.py` 检查浏览器、下载和数据不一致时的阻断；录制参数见[视频说明](../视频说明.md)。

## 原创 F 的完整工程检查

`python tools/project_gate.py examples/F_Pulse_R2` 检查 R2，省略目录时检查 R1。工具使用 Pillow 核验快照。加入 `--recompute` 后，使用 Shapely 2.x 从原生 PCB 和 Gerber 重算装配、同网焊盘、铜路、回地与制造文件数据。加入 `--report <新文件>` 可保存报告。退出码 1 表示存在失败、阻断或待核。报告复算不调用 EDA。

当前完整几何程序只支持 Pulse 的两层、直线板框和顶面元件。移植到新项目时应替换板级几何参数、引脚约束、NC 处理及制造档案结构。通用入口 `contest_audit.py review` 继续适用于符合其输入结构的单页案例。历史审查证据缺失时不补填。

使用 `python tools/build_review.py --check` 检查页面索引。新修订须另存并取得对应阶段的原生证据，再运行两版工程门禁和 `python tools/build_review.py`。保留历史报告。

### 封装图纸与投板前核对

- [通用图纸工具](../docs/封装图纸核对.md)对照人工核准的 JSON 和单个 PCB 的嵌入封装。R2 有 4 个位号、24 个焊盘匹配。使用 `--all` 会因另 32 个器件缺配置返回 1。
- `python tools/pulse_preflight.py --r2 --check` 复查 R2 的尺寸记录和电容预算。换为 `--r2 --require-ready` 预期返回 2，表示有未关闭事项。去掉 `--r2` 可检查 R1。
- `python tools/live_pulse.py --r2` 使用原生 CLI 操作临时副本。它会重铺、执行原理图与 PCB 检查、回读飞线并复查 140 个逻辑脚。
- `python tools/package_pulse.py ../Pulse-review.zip` 打包两版原生工程、证据、测试、离线评审页及视频。输出必须是新文件名。

## 参赛版 CLI 证据检查

`contest_audit.py` 不启动 EDA，也不写工程。标准输出为 UTF-8 JSON。退出码 0 表示所请求范围内未发现阻断，1 表示有错误、待核或证据缺失。命令参数错误由 argparse 返回 2。单项状态 `not_specified` 和 `not_requested` 不计作已验证。

### 导入前逐脚检查

```sh
python tools/contest_audit.py pins netlist.json inventory.json --policy project-policy.json
```

使用嘉立创 CLI 导出的 v2 网表，支持原始 `components` 或 `value.nl` 内嵌 JSON。每个元件提供 `props.Designator` 和 `pinInfoMap[脚号].name/net`。输入清单按[规则路由](../references/task-routing.md)建立。若 `source_sha256` 绑定其他工程文件，在清单单列原始网表文件的 `netlist_sha256`。若所有网络含 `pins` 列表，另核对有网引脚归属。

可省略 `--policy`。以下是单个项目约束的格式示意，实际值须取自项目资料。

```json
{
  "basis": "器件数据手册对应页码、引脚表和接口定义",
  "positive_rails": ["+3V3"],
  "expected_pins": {"U1.1": "VIN_5V", "U1.2": "+3V3"},
  "pairs": [{"plus": ["USB1.A6", "U2.1"], "minus": ["USB1.A7", "U2.2"]}]
}
```

优先核对明确脚位约束，通用筛查覆盖常见 VDD、VCC、GND 和 VSS 变体。只有网络类别有依据且正电源明确时才报告地脚误接正电源。负电源、不同接地域、VREF、VIN/VOUT、复用脚与特殊偏置需按资料确认，另列 `expected_pins`。差分约束按直连段给出两边端点，串阻两侧分段列出。单脚网络列待核。未列入约束的无名脚、负载、外部条件和电气极限仍须审查。

### 保存与重开复核

```sh
python tools/contest_audit.py review examples/E_STM32G474RET6/repro_codex --gif
python tools/contest_audit.py examples
```

三个命令都接受 `--report 新文件.json`，保存完整结果后只在终端显示摘要。已有文件会保留。成品含泪滴时，另读 `first_pass.json`，校验首检时间顺序、首检 DRC 和飞线、两次逐脚网表及重铺记录。没有初次源板快照时只能核对记录，无法复原当时铜形。

第二条命令需要本地 A～E 六套完整复现目录及 Pillow。缺少原生工程的副本仍可运行下方单元测试。完整示例包含禁用的 D 反例，预期退出码为 1。参阅[结果](../evidence/contest-audit/README.md)。

| 证据 | 核验范围 |
| --- | --- |
| 案例目录下以工程名命名的文件夹 | 单工程、单图页、单 PCB，分别为 `.eprj3`、`.esch2`、`.epcb2`。核对工程名、UUID、实际启用铜层、符号脚名、原生 PAD_NET 与 WIRE 的 NET 属性数量。自动命名空值单列。 |
| `evidence/inventory.json`、`schematic.json`、`pcb.json` | 前者含 `schematic_sha256` 与绑定 PCB 的 `source_sha256`。后两者使用 `pins[位号].pins[脚号]`、`drc` 及 PCB 的 `rat`。比较四份有网引脚表。空脚和机械脚单独审查。 |
| `evidence/reopened.json` | 核对三个源文件摘要、CLI 版本和完整连通性口径、前后图元计数、错误、警告及飞线。不能据此追认新一次 DRC。 |
| `evidence/native-rules.json` | 按[项目约束](../profiles/contest-examples.json)对照 CLI 类成员、父类及子网 Track、原生 NET/RULE_SELECTOR/RULE、单位与各配置行的最小/默认/最大值。只检查已配置规则，实际铜宽和载流能力另审。可通过 `--policy` 提供单项目对象。 |
| `evidence/gate.json`、`stage-layout.json`、`stage-final.json` | 分开记录规则门禁、布线前独立快照和最终 PCB-V07 审查。阶段报告引用的文件都需在案例目录内。不能用最终快照追认布局阶段通过。 |
| 可选 `--gif` | 读取 `gif_frames/manifest.json`、PNG、`evidence/gif-check.json` 与三份 `*_SCH.gif`、`*_PCB.gif`、`*_ALL.gif`。检查阶段次序、渐进的连线和布局、终帧计数、文件摘要及 GIF 解码帧唯一性。仅适用于参赛版逐步回放格式。不能证明截图构图、原始采集真实性或与渲染成品逐像素一致。 |

离线复核只判断已有证据是否一致。授予生产放行前仍须核对当前实际板件、工程审查、制造文件与必要的实测。

## 绘制辅助函数

`design_checks.py` 把现有教学/实战工程暴露过的真实短板固化为可运行检查。全部离线、纯标准库，不修改工程，只做检查与留证。

## 五项能力

| 能力 | 函数 | 针对的真实短板 | 严重度 |
|---|---|---|---|
| 封装/引脚映射校验 | `footprint_pin_map()` | LED 教学工程曾靠人工发现 6 处符号—焊盘关联错误、重复网名 | 缺脚/网表越界=error；封装多脚=warn（可能 NC，需人工确认） |
| 网名/端点/转角规则 | `net_endpoint_check()` | STM32 工程端点不在 10 网格、flag 过密、网名端点重合导致全局短接；90° 转角 | 非网格/不同网端点重合=error；90° 转角=warn |
| PCB-V07/V08 证据 | `pcb_stage_evidence()` | 规则门禁与 EDA DRC 是两个独立验收，曾存在只跑其一的风险 | 门禁或 DRC 未过、修订不一致、缺逐脚供电/回地证据=issue |
| step-capture 清单 | `build_manifest()` / `write_manifest()` | 旧 GIF 只有 8–12 帧"逐段回放"，非真实连续过程 | 缺任一帧 `complete=false`，帧哈希+字节数落盘 |
| 布局间隙与最小通道 | `layout_clearance()` | 例子 B 首轮布局 Y1 与 C5/C6 实体重叠、C8 贴住 U2、去耦电容挤在 U1 一侧堵死逃线；只按"能否连上"布件，后续布线 155 处间距冲突 | 实体重叠=OVERLAP、通道<40mil=TIGHT、超板框边距=BOARD |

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

# ⑤ 布局间隙（布局先行：先过这关再连线、再板框铺铜）
r = layout_clearance({
    "U1": (1150, -700, "LQFP-48_L7.0-W7.0-P0.50-LS9.0-BL"),
    "C2": (1050, -410, "C0603"),
    "Y1": (400, -700, "CRYSTAL-SMD_L11.4-W4.7-LS12.7"),
    "C5": (220, -900, "C0603"),
})
assert r.ok, r.to_dict()   # 0 项违规：无重叠、通道 >=40mil、板框内缩 30mil
```

`layout_clearance()` 的 `layout` 为 `{位号: (x, y, 封装名)}`（单位 mil）；封装实体半宽/半高由
`DEFAULT_BODY_HALF` 提供，可用 `body_half=` 覆盖。`channel` 默认 40mil（容纳 10mil 线宽 +
两侧间距），`board` 默认与例子 B 板框一致，`board_margin` 默认 30mil。默认线宽/间距口径来自
EDA 实读的设计规则（最小线宽 5mil、默认 10mil、DRC 要求间距 0.40157）。

## 与 boardcraft 规则的关系

这些函数不替代规则，而是把规则里**可机械判定的部分**自动化：SCH-01~34 的焊盘映射与网名端点、PCB-G06/R07/R11 的过孔/转角/线宽、PCB-V07/V08 的证据分离、以及"布局阶段为连线预留最小距离"这一流程约束。不可机械判定的部分（封装 3D 是否匹配实物、电容偏压有效值、装配空间是否真的够手焊、密脚扇出是否可制造）仍按 boardcraft 原文由工程审查完成，工具不宣称覆盖。

## 测试

```bash
python tests/test_design_capabilities.py
python tests/test_contest_audit.py
python -m unittest discover -s tests -p "test_*.py"
```
