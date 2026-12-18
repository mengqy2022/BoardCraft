# 5 V 按键指示灯

直流供电、极性、限流、按键与丝印。

- 6 个器件全部重排。J1 输入经 C1、C2 所在的电源节点送至 R1，按键闭合后 LED 亮。VCC 走 20 mil，两面 GND 铺铜。
- 在 5 V 输入、LED 正向压降假设 2 V 时，1 kΩ 限流电阻对应约 3 mA。LED 实际压降、按键内部接点和 J1 极性需按来料核实。
- 供应商属性待核对，涉及 J1。

检查了 14 个引脚项和 4 个非空网络。原理图 0 错误、1 个警告项，PCB 完整 DRC 0、飞线 0。仅供复核，未放行生产。

[工程](BoardCraft_A_Codex/BoardCraft_A_Codex.eprj3) · [原理图](A_SCH.gif) · [PCB](A_PCB.gif) · [全程](A_ALL.gif) · [原理图成图](evidence/schematic.png) · [PCB 成图](evidence/pcb.png) · [原理图 DRC](evidence/schematic.json) · [PCB DRC](evidence/pcb.json) · [逐脚核对](evidence/diff.json) · [规则](evidence/rules.json) · [网表](evidence/nets.csv) · [复核](evidence/reopened.json) · [对照](evidence/workbuddy.json) · [铜路](evidence/geometry.json) · [参考地](evidence/signal-review.json) · [阶段审查](evidence/stage-final-result.json)
