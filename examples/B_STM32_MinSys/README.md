# 核心案例 1 · STM32F103C8T6 最小系统（主案例）

> 证明目标：BoardCraft 能读取真实 EDA 工程、理解原理图与关键电气网络，并形成可核验的验收证据。
> 本文件只写**公开仓内可直接访问**的入口与已实测命令；依赖本地归档的深度门禁在文末如实标注 `NOT_EXECUTED`。

## 1. 公开仓入口

| 类型 | 路径 |
|---|---|
| 原生工程（WorkBuddy 实证轮） | [BoardCraft_B_Codex.eprj3](repro_codex/BoardCraft_B_Codex/BoardCraft_B_Codex.eprj3)（含 `sch/Main/P1.esch2`、`pcb/PCB1.epcb2`） |
| 原理图审查与 DRC 证据 | [SCHEMATIC_REVIEW.md](../../evidence/SCHEMATIC_REVIEW.md)、[原理图DRC.json](evidence/原理图DRC.json)、[原理图网表_JLCEDA.json](evidence/原理图网表_JLCEDA.json)、[器件清单.json](evidence/器件清单.json) |
| PCB 收敛证据 | [PCB最终_DRC0_布线证据.json](evidence/PCB最终_DRC0_布线证据.json)、[PCB_DRC_当前未收敛.json](evidence/PCB_DRC_当前未收敛.json)（历史过程记录）、[pcb_route_final.json](evidence/pcb_route_final.json) |
| 双侧几何对照 | [workbuddy.json](repro_codex/evidence/workbuddy.json)、[geometry.json](repro_codex/evidence/geometry.json)、[电气评审 CLI 证据](../../evidence/electrical-suite-cli.json) |
| 交互评审页 | [跨工程电气评审](../../review/electrical-suite.html)、[跨板验证](../../review/transfer.html)、[PCB 质量评估](../../review/quality.html) |

## 2. 可直接复现的命令（在仓库根目录执行）

依赖：Python 3.10+，`python -m pip install Pillow "shapely>=2,<3" scipy`。以下命令均已在公开仓实测通过（退出码 0）：

```sh
python -B tests/test_schematic_drc_evidence.py       # 4 tests OK：0 error / 0 短路 / 11 warn、15 关键网名
python -B tools/electrical.py --check                # 复算 5 份电气报告，含 BoardCraft_B_Codex 102 pins / 6 候选电容 / 7 路径 / 11 review items
python -B tools/transfer.py --check                  # A/B 跨板线宽对照：B tp=8 fp=0 fn=0 tn=17，Production HOLD
python -B tools/boardcraft.py check --coverage       # 86 条规则映射 + 9 条机械判据，OK
```

`test_schematic_drc_evidence.py` 核对的是 [SCHEMATIC_REVIEW.md](../../evidence/SCHEMATIC_REVIEW.md) 中第二轮真实 DRC 记录，**不是本次在线重跑 EDA**；在线 DRC 须在本机安装嘉立创 EDA 专业版并取得授权会话。

## 3. 历史实证结论（对应证据文件，不追认为本次执行）

- 原理图：5 功能分区、20 器件、15 个关键网名齐全；第二轮严格 DRC **0 error / 0 fatal / 0 短路 / 0 ONENETNAME**，11 条 warn（ONENETNAME×8 + CHECKFLOATPIN×3）逐条分类，见 [SCHEMATIC_REVIEW.md](../../evidence/SCHEMATIC_REVIEW.md)。
- PCB 收敛：板框修正为 layer 11（BOARD_OUTLINE）+ 闭合 Polyline 后，极速引擎布线完成，19 器件 / 259 走线 / 36 过孔 / DRC 0 error / 0 warning；销毁会话从磁盘重开复核一致，见 [PCB最终_DRC0_布线证据.json](evidence/PCB最终_DRC0_布线证据.json)。
- 双侧对照：WorkBuddy 轮 259 线 / 36 孔 / 581.317 mm，Codex 轮 131 线 / 24 孔 / 247.876 mm，且 Codex 轮修复 5 处引脚网名（`C9.1/2`、`R3.1`、`SW1.2/4`）；两轮布线器与后处理不同，**不作模型能力排名**，见 [workbuddy.json](repro_codex/evidence/workbuddy.json)；跨模型结论详版保存在本地归档，来源口径见 [SOURCES.md](../../docs/SOURCES.md)。

## 4. 公开仓限制与完整复验

- `python tools/contest_audit.py review examples/B_STM32_MinSys/repro_codex`、`python tools/judge_demo.py` 等深度门禁在当前公开仓返回退出码 1（`blocked`）：所依赖的 6 套完整复现目录、分步 GIF 与原生副本在 Phase 3 归档中移出，状态为 `NOT_EXECUTED`，**不伪造 PASS**。
- 恢复完整 298/298 单测与 14/14 主检查：将 `E:\BoardCraft-Local-Evidence-20261230\` 按原相对路径复制回仓后复验；口径见 [Phase 3 报告](../../docs/audit/phase3-report.md) 与 [本地归档说明](../../docs/audit/LOCAL_ARCHIVE.md)。
- 未验证：样机、电源纹波、SWD/HSE/USB 枚举、温升、EMC、制造放行；PCB-V07 装配空间与逐脚供电/回地独立门禁亦未在本轮执行。DRC 零错误不等于工程整体合格。
