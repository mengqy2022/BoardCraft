# 0–20 mA 电流输出 · 原样对照

升压换流、运放反馈、ADC、输出级、晶振与 USB。

- 严禁打样或上电。原理图和原板快照均把 STM32G071C8T6 的 U6.7 标为 VSS/VSSA 并接到 +3V3。逐脚复现仍能通过 DRC。
- 保留原始 78 个器件坐标、265 个引脚项和 45 个网络。重画功能框和网标，局部重布 USB 与 VBUS。38 项引脚网名与 WorkBuddy 不同，按网络所含引脚集合比较，拓扑无变化。请优先审阅下方 U6 修正版。
- 供应商属性待核对，涉及 U3、R14、R17、R18、R19、R20。
- USB 铜线总长 / 对层地铜投影缺口估计值，单位 mm。USB_D+ 7.92 / 0.00，USB_D- 12.23 / 0.00。含分支，不能作为端到端偏斜或 90 Ω 证明。

检查了 265 个引脚项和 45 个非空网络。原理图 0 错误、1 个警告项，PCB 完整 DRC 0、飞线 0。仅供复核，未放行生产。

[工程](BoardCraft_D_Codex/BoardCraft_D_Codex.eprj3) · [原理图](D_SCH.gif) · [PCB](D_PCB.gif) · [全程](D_ALL.gif) · [原理图成图](evidence/schematic.png) · [PCB 成图](evidence/pcb.png) · [原理图 DRC](evidence/schematic.json) · [PCB DRC](evidence/pcb.json) · [逐脚核对](evidence/diff.json) · [规则](evidence/rules.json) · [网表](evidence/nets.csv) · [复核](evidence/reopened.json) · [对照](evidence/workbuddy.json) · [铜路](evidence/geometry.json) · [参考地](evidence/signal-review.json) · [阶段审查](evidence/stage-final-result.json)
