# 来源、贡献和使用范围

| 内容 | 署名和来源 | 本次贡献与范围 |
| --- | --- | --- |
| [Pulse R2](../examples/F_Pulse_R2/README.md) | 基于自建 R1 的项目内封装修订、独立 CLI 回读、图纸检查器及同尺度叠图。 | [实用料号](../examples/F_Pulse_R2/purchase.csv)和[厂家图纸与页码](../examples/F_Pulse_R2/PREFLIGHT.md)分别列示。[图纸配置](../profiles/pulse-land-patterns.json)记录人工核对的数据与来源，不分发原始 PDF。 |
| [Pulse R1](../examples/F_Pulse/README.md) | 参赛版自建电路、PCB、固件和交互评审视图。嘉立创器件库型号见 [BOM](../examples/F_Pulse/bom.json)。 | 使用嘉立创 CLI 生成画布回放与复核记录。器件库、厂商规格和工具不计入原创内容。参考资料见[设计输入](../examples/F_Pulse/DESIGN.md)。 |
| BoardCraft 参赛版 | [mengqy2022/BoardCraft](https://github.com/mengqy2022/BoardCraft) | 将实际工程转换为规则清单、CLI 流程、正反例、离线检查器、证据报告和演示。原创说明指本项工作，电路及库另列。 |
| 早期 boardcraft v3.0.2 | 作者已有作品，CC BY-SA 4.0。见 [原始时间和继承清单](../provenance.json) | 早期规则与测试保留署名，参赛版扩展了路由、证据和实例。两个版本独立运行。 |
| A / B | 作者的按键 LED 教学板与 STM32F103 实战工程 | 在原模板上重新分区、布局、布线和录制。B 的 USB 预留不能当作可用传输链路。 |
| C | [立创·GD32E230 开发板](https://oshwhub.com/li-chuang-kai-fa-ban/li-chuang-gd32e230-zui-xiao-xi-tong-ban)，立创开发板团队，创建者账号 eda_nqhjnjnc。原页面许可标为 GPL 3.0 | 2026-12-18 归档的双层比较副本沿用原图及大量原始几何，局部调整位置与布线。保留 [可编辑源文件](../examples/C_GD32_4Layer/repro_codex/BoardCraft_C_Codex/)和 [GPL 3.0 许可文本](../LICENSES/GPL-3.0.txt)。该副本按上游条件提供。 |
| D | 嘉立创 EDA 初级练习的 0–20 mA 电流输出板，来源说明见 [历史记录](../examples/D_0_20mA/README.md) | 按用户提供的工程重画，原样与 U6 接地修正分开。保留大量原布线和位置，原电路设计归原作者。两版仅供设计方法核验。 |
| E | 嘉立创 EDA 初级考证练习题二 STM32G474RET6 开发板。见[题目来源](../examples/E_STM32G474RET6/README.md) | 按题图与 BOM 练习，调整供电规则与布局布线，未作为考试提交。 |
| 器件、符号与封装 | 嘉立创 EDA 库、器件厂商及各自权利人 | 复现文件包含工程所用库对象。供应商资料、器件商标及外部工具的许可分别适用。 |

仓库自有文字、规则和辅助代码按 [CC BY-SA 4.0](../LICENSE.txt) 共享。第三方内容保留原权利及适用条款。未将原题包、供应商 PDF 或私人备份作为发布包提供。D、E 收录的是作者在所提供资料基础上生成的复现工程，提交人表示可以公开，未找到可独立确认的原题开源许可文本。本文不授予超出权利人授权的再分发权。原始规则与参考依据见 [索引](../references/sources.md)。

GPL 3.0 许可文本来自 [SPDX License List](https://github.com/spdx/license-list-data/blob/main/text/GPL-3.0-only.txt)。具体作品范围以原项目声明为准。

## 独立复核口径（2026-12-23 13:08 用户明示决策）

提交人/用户明示接受机器门禁 + 可重放证据，替代组织意义独立复核（三方案中的③），决定已同步记入工作区 `HANDOFF.md`。机器侧可重放证据见重放包 `runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/`（`PASS_REPLAY_ONLY`、反例 10/10、证据包 470/470 SHA 一致；上下文隔离新会话复放已留证，并如实标注非第三方独立主体）。

范围与边界：本决定仅替代「由 Codex/第三方担任组织独立复核主体」这一项；**不替代** 6 类责任方签署原件与 16 项验收契约、`--r2 --require-ready` 门禁、共同制造条件、材料归属授权确认、样机实测/EMC 认证/热实测/DFM、场求解或生产放行；当前仍为 `production_release=false`、`hardware_tested=false`，不排名、不计算分差。改动或撤回该口径须由用户再次明示并留痕。
