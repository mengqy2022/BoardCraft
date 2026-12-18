# GD32E230 双层开发板

双层可行性、USB 回流、双晶振、双面装配。

- 以原作者双层图和 PCB 为依据，恢复双层并保持 53.34 × 22.86 mm。移动底面 U2，重画 USB 与串口扇出，调整 +5V 过孔并增设回流地孔。相对原始双层板保留 352 段几何。
- 原图保留 PB2、PF6、PF7 单脚网。USB 正负线各换层一次，双层地面有投影缺口，32 kHz 网络还连接排针。部分 MCU 电容在背面。最小过孔为 18/12 mil，应核对环宽和厂商能力。
- 供应商属性待核对，涉及 USB1、LED1、LED2、SW1、U2、H1、H2、H3、H4。
- USB 铜线总长 / 对层地铜投影缺口估计值，单位 mm。USB_D+ 15.86 / 3.58，USB_D- 14.58 / 9.39。含分支，不能作为端到端偏斜或 90 Ω 证明。

检查了 178 个引脚项和 52 个非空网络。原理图 0 错误、4 个警告项，PCB 完整 DRC 0、飞线 0。仅供复核，未放行生产。

[工程](BoardCraft_C_Codex/BoardCraft_C_Codex.eprj3) · [原理图](C_SCH.gif) · [PCB](C_PCB.gif) · [全程](C_ALL.gif) · [原理图成图](evidence/schematic.png) · [PCB 成图](evidence/pcb.png) · [原理图 DRC](evidence/schematic.json) · [PCB DRC](evidence/pcb.json) · [逐脚核对](evidence/diff.json) · [规则](evidence/rules.json) · [网表](evidence/nets.csv) · [复核](evidence/reopened.json) · [对照](evidence/workbuddy.json) · [铜路](evidence/geometry.json) · [参考地](evidence/signal-review.json) · [阶段审查](evidence/stage-final-result.json)
