# STM32F103 最小系统

电源、复位、启动、晶振、SWD、USB 预留。

- 19 个器件重排重布。修复 C9 两脚悬空、SW1 漏接脚和复位下拉。R3 改为 10 kΩ 上拉，C5、C6 从 100 nF 调到 30 pF。按两只等值电容与 5 pF 杂散估算，等效负载约 20 pF，仍需匹配晶体实物。
- CH340C 仅保留 UART 侧连接。没有 USB 插座，USBFS_DM、USB_DP、USB_DM 各只有一个引脚。R2 为 5.1 kΩ，不能视为已完成 USB 全速上拉设计。J2 只有 SWDIO、SWCLK，调试还需共地及电压参考。
- 供应商属性待核对，涉及 J1、J2。
- USB 铜线总长 / 对层地铜投影缺口估计值，单位 mm。USBFS_DP 7.22 / 2.27。含分支，不能作为端到端偏斜或 90 Ω 证明。
- 按节点整段检查，23 个直线图元加宽到 20 mil。保留 10 mil 的位置与相邻障碍见降宽记录。

检查了 102 个引脚项和 15 个非空网络。原理图 0 错误、4 个警告项，PCB 完整 DRC 0、飞线 0。仅供复核，未放行生产。

[工程](BoardCraft_B_Codex/BoardCraft_B_Codex.eprj3) · [原理图](B_SCH.gif) · [PCB](B_PCB.gif) · [全程](B_ALL.gif) · [原理图成图](evidence/schematic.png) · [PCB 成图](evidence/pcb.png) · [原理图 DRC](evidence/schematic.json) · [PCB DRC](evidence/pcb.json) · [逐脚核对](evidence/diff.json) · [规则](evidence/rules.json) · [网表](evidence/nets.csv) · [复核](evidence/reopened.json) · [对照](evidence/workbuddy.json) · [铜路](evidence/geometry.json) · [参考地](evidence/signal-review.json) · [阶段审查](evidence/stage-final-result.json) · [降宽位置](evidence/width.json)
