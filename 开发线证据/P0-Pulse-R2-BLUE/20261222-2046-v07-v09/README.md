# 候选 26 · PCB-V07 final 阶段记录与 PCB-V09 六类证据

**结论：`check_pcb_stage.py --stage final` 返回 OK（覆盖与哈希新鲜度）；这不是 P0.3 关闭、生产放行或独立复核。**

用户指令「先给候选 26 建 V07 stage 记录，补齐 V09 六类证据」。本轮在已连接 EDA 环境下，把候选 26 的正式 PCB 绑定进一份全新的 final 阶段记录，并按**当前铜路重新计算**几何/装配/逐脚供电/压降/线长等证据，而不是复制原版 `examples/F_Pulse_R2/evidence/stage-final.json` 或只刷新哈希。

## 身份与绑定

| 项 | 值 |
|---|---|
| stage 记录 | `PCB_STAGE_FINAL.json`（`schema_version=1`, `project=BoardCraft_F_Pulse_R2`, `revision=R2-BLUE-candidate26`, `stage=final`） |
| 绑定 PCB | `pcb/PCB1.epcb2` = `B_c26/pcb/PCB1.epcb2` 字节副本，SHA-256 `2e186399c2d2df3456c3bb820daac289cdf39eb3c32e5c9359c0058f2a280ab3`（`20261222-0915-r2/result.json` 的 `after.source_sha256`） |
| 当前 EDA 等价态 | `../20261222-2020-ab-terminal/B/pcb/PCB1.epcb2`，SHA `241079ca…`；几何签名与候选 26 源逐类一致，字节差异来自重铺/保存元数据，见 `evidence/equivalence.json` |
| CLI | JLCEDA Pro `4.1.128.eafc08c8`，`doctor connected:true`；`session list` 只剩用户窗口 alive |

`--pcb` 与 `artifacts.pcb.path` 指向同一文件，关闭了历史 BLOCKED 项 `pcb artifact must be the current source passed with --pcb`。**两份 PCB 不字节相同这件事被显式记录，未做摘要替换**：CLI 捕获属于 20:20 A/B 终检的当前 EDA 等价态，其适用性由 `equivalence.json` 的 LINE/VIA/TEARDROP/POUR/POURED/COMPONENT/PAD_NET 签名与 geometry/copper 复算结果比对支撑。

## 生成的证据（`evidence/`）

| 文件 | 来源与作用 |
|---|---|
| `geometry.json` | `pulse_geometry.measure` 对候选 26 PCB 重算：40 装配对象、1126 对同网焊盘间隙、7 组供电试布、层/孔/锁定 |
| `copper.json` | `pulse_geometry.copper_review` 重算：117 条带网物理铜路、7 条去耦回流、0 直角、48 过孔、55 泪滴、13 处 10 mil 局部降宽、按网长度 |
| `stage-inventory.json` | 从当前 PCB 原生 `COMPONENT.Designator` + `PAD`(NPTH) 导出 40 对象；从同工程分类 inventory 的 power/ground nets 导出 67 电源脚 |
| `inventory-export.json` | 导出来源、脚名分类方法（`pin-check.json` 的 `rail_pins`/140 命名脚，不靠网名推断）、覆盖比较、逐项装配状态 |
| `engineering-review.json` | **PCB-V09 六类**：每类含对象、当前修订、依据、方法/条件、验收值、结果/裕量、证据键、未关闭项 |
| `cli-evidence.json` | 20:20 A/B 终检 B 侧 + 19:54 live DRC 的 CLI 事实汇总与 12 份原始捕获的 SHA/字节数 |
| `equivalence.json` | 候选 26 源 ↔ 当前 EDA 等价态的几何签名与复算报告比对 |
| `rule-gate.json` | 本轮 `check_pcb_rule_gate.py` 退出码 0、命令、范围说明 |

`artifacts` 共 25 项，全部 SHA-256 实测；`checks` 25 项（等于 `FINAL_CHECKS`）、`components` 40 项、`power_pins` 67 项逐项有 `status/evidence/rationale`。逐器件 rationale 由 `geometry.component_measurements` 生成（邻近对象、工具净距、板边距、装配状态）；逐电源脚 rationale 由 `copper.paths` + `copper.loops` 生成真实铜链与回地路径。

## PCB-V09 六类结论（当前修订）

| 类别 | 关键数值 / 结果 | 未关闭项 |
|---|---|---|
| 电气连接 | 140/140 逐脚一致、`pins_match=true`、飞线 0、sch/pcb DRC 均空、格式门禁 0/0 | ERC 未单独出报告；接口实测未做 |
| PI | VBUS+3V3+GND 235.208 mm；10 mil×35 µm/2.1e-8 Ω·m/100 mA 主项压降 55.56 mV，合计约 81.36 mV < 100 mV 预算；7/7 去耦回流 | 电流分布与 BLUE 近端回流场求解、C1/C3 有效容量、启动/阶跃/插拔压降 |
| SI | SWCLK 19.934 / SWDIO 15.806 / TEMP 18.357 / **BLUE 14.142 mm**（基线 14.320985，缩短 0.178547）；0 直角 | 边沿、I²C 上升时间、ADC 噪声；无阻抗仿真 |
| EMC | 线性电源无 SW、无外部振荡器；CC 保护先于下拉；loops 7/7、底层地铜 | ESD/辐射/热插拔实测；BLUE 近端回流场求解 |
| THERMAL | 沿用同工况估算 167 mW / 184 °C/W：约 31 °C 温升、50 °C 环境结温约 81 °C；电源铜路与器件未变 | 温升/NTC 自热/满负载实测；无热仿真 |
| FAB | 工具净距 0.7797 mm（≥0.70）、板边距 0.5588 mm（≥0.30）、独立焊盘 9.044 mil（≥6）；55 泪滴、48 过孔、GBL `pass_gate=true`、failures/pending 空 | 板厂/装配厂能力版本、DFM、USB 配合、钢网与焊端覆盖 |

六类均为**设计审查/离线复算/导出一致性**结论，不升级为样机性能、仿真或合规通过；`not_applicable` 只用于 `PCB-P10`、`PCB-L18`、`PCB-R18`、`PCB-R14/R17` 四类有分类依据的对象，未把需要而未做的验证写成不适用。

## 门禁与回归

- `python engineering/tools/check_pcb_stage.py <本目录>/PCB_STAGE_FINAL.json --pcb <本目录>/pcb/PCB1.epcb2 --stage final` → `PCB stage review evidence OK`，退出码 0。
- 反例探针 5/5 按预期拒绝：过期 geometry 哈希、`PI: not passed`、缺 `components.USB1`、`pcb` artifact 不等于 `--pcb`、`--stage layout` 错阶段；探针临时文件已删除。
- 全套 **231 项单测 OK**（64.761s）、规则门禁 PASS、`quality.py --check` 与 `electrical.py --check` 归档复算通过、`production HOLD`。

## 边界与下一步

**未关闭**：BLUE 近端回流场求解、样机实测/EMC 认证/热实测/DFM、板厂与装配厂能力版本及共同制造条件、`ranking_blockers`、preflight 四组、材料归属授权确认与 `SOURCES.md` 澄清、Codex/第三方组织意义上的独立复核。**生产 HOLD、不排名、分差 null**。

本轮未改候选 26、原版、工具源码、全局 Skill 与安全策略；未提交、未推送（按约定等用户确认）。

复现：`python -B build_v07_v09.py`（需 `PYTHONPATH=E:/Temp/BoardCraftGeometry`）；可重复运行，重跑仅刷新 UTC 并按实测重写 SHA，门禁仍通过。输出 `PCB_STAGE_FINAL.json` 与 `verdict.json`（机器可读结论）。
