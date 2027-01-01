# 核心案例 3 · Pulse R2 原创进阶案例

> 证明目标：BoardCraft 的规则、检查器与证据门禁能够迁移到原创的复杂工程，并支持设计—修订—验收闭环。
> 本案例为参赛原创电路与 PCB（基于自建 R1 的封装修订），器件库、厂商规格与外部工具归各自权利人；F 的位号与数值只适用于该板。

## 1. 公开仓入口

| 类型 | 路径 |
|---|---|
| 原生工程 | [BoardCraft_F_Pulse_R2.eprj3](BoardCraft_F_Pulse_R2/BoardCraft_F_Pulse_R2.eprj3)（含 `sch/Main/P1.esch2`、`pcb/PCB1.epcb2`） |
| 设计输入与物料 | [intent.json](intent.json)（电源域与关键脚预期）、[bom.json](bom.json)、[封装图纸配置](../../profiles/pulse-land-patterns.json) |
| 阶段与验收证据 | [project-gate.json](evidence/project-gate.json)、[stage-final.json](evidence/stage-final.json)、[stage-layout.json](evidence/stage-layout.json)、[live-cli.json](evidence/live-cli.json)、[preflight.json](evidence/preflight.json)、[patterns.json](evidence/patterns.json)、[cam.json](evidence/cam.json) |
| 交互评审页 | [Pulse R2 主评审页](../../review/index.html)、[故障实验室](../../review/lab.html)（输入工程/SHA 与逐项判据见 [离线测试案例](../../docs/离线测试案例.md)） |

## 2. 可直接复现的命令（在仓库根目录执行）

依赖：Python 3.10+，`python -m pip install Pillow "shapely>=2,<3" scipy`。以下命令均已在公开仓实测通过（退出码 0）：

```sh
python -B tools/pulse_preflight.py --r2 --check   # R2 尺寸与电容预算复算，输出 "Pulse R2 | drawing comparison reproducible"
python -B tools/electrical.py --check             # 含 BoardCraft_F_Pulse 140 pins / 5 bypass candidates / 5 paths / 1 review items | HOLD
python -B tools/boardcraft.py check --coverage    # 86 条规则映射 + 9 条机械判据，OK
python -B tools/boardcraft.py doctor              # 离线依赖与原生 CLI 环境自检
```

`preflight.json` 的 `status` 为 `needs_review`、`production_release: false`、`hardware_tested: false`——尺寸与电容预算可复算，但 USB-C 插合深度、RGB 亮度与钢网、按键装配、稳压器有效电容等仍需供应商确认或实测，见 [preflight.json](evidence/preflight.json) 的 `issues`。

## 3. 历史实证结论（对应证据文件，不追认为本次执行）

- CLI 实查（`JLCEDA Pro 4.1.128.eafc08c8`，2026-12-18）：在临时副本重铺铜并执行 `check(true,false,true)` 与 `getRatlines`，140 个逻辑脚原理图/PCB 一致，见 [live-cli.json](evidence/live-cli.json)。
- 封装图纸核对：4 个位号 / 24 个焊盘与标称几何匹配；其余 32 个器件未在图纸配置覆盖内，用 `--all` 会因缺配置返回 1，见 [patterns.json](evidence/patterns.json) 与 [封装图纸核对](../../docs/封装图纸核对.md)。
- 规则门禁与阶段证据：[stage-layout.json](evidence/stage-layout.json)、[stage-final.json](evidence/stage-final.json) 与 [project-gate.json](evidence/project-gate.json) 记录布局、布线、泪滴与 CAM 的阶段判据；`production_release` 恒为 `false`，EMC/PI/SI/THERMAL/FAB 等须外部证据，不以 DRC 零错误代替。

## 4. 公开仓限制与完整复验

- `python tools/project_gate.py examples/F_Pulse_R2`、`python tools/pulse_lab.py --check`、`python tools/build_review.py --check` 在公开仓返回退出码 1（`blocked`）：`gif_frames/00.png`、布局阶段 `layout.epcb2`、分步截图、过程 GIF 与评审 ZIP 在 Phase 3 移出公开仓，状态为 `NOT_EXECUTED`，不伪造 PASS。
- 恢复完整 298/298 单测与 14/14 主检查：将 `E:\BoardCraft-Local-Evidence-20261230\` 按原相对路径复制回仓后复验；见 [Phase 3 报告](../../docs/audit/phase3-report.md) 与 [本地归档说明](../../docs/audit/LOCAL_ARCHIVE.md)。
- 未验证：样机实测、电源纹波、温升、EMC、制造放行；本软件仅提供绘图与静态设计检查能力。
