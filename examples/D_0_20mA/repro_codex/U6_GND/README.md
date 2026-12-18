# 0–20 mA 电流输出 · U6 修正版

承接 D 的检查项，另查 U6 地脚和 C17 回路。

- 从 D 单独派生。原图与 PCB 同步将 U6.7 改为 GND，并接附近地过孔。只移动 C17，100 nF 正端至 U6.6 的焊盘中心距由 7.621 mm 降至 1.821 mm。铜对象检查可追溯 C17.2 到 U6.7 的回地路径。
- 与原图相比只有 U6.7 一处网名差异，单列评估。Q1、Q2 各有同号 2 脚双图元相交，须核对厂商复合焊盘。0–20 mA 精度、输出合规电压、短路保护和负载温升均未实测。
- 供应商属性待核对，涉及 U3、R14、R17、R18、R19、R20。
- USB 铜线总长 / 对层地铜投影缺口估计值，单位 mm。USB_D+ 7.92 / 0.00，USB_D- 12.23 / 0.00。含分支，不能作为端到端偏斜或 90 Ω 证明。

检查了 265 个引脚项和 45 个非空网络。原理图 0 错误、1 个警告项，PCB 完整 DRC 0、飞线 0。仅供复核，未放行生产。

[工程](BoardCraft_D_U6_GND/BoardCraft_D_U6_GND.eprj3) · [原理图](D_SCH.gif) · [PCB](D_PCB.gif) · [全程](D_ALL.gif) · [原理图成图](evidence/schematic.png) · [PCB 成图](evidence/pcb.png) · [原理图 DRC](evidence/schematic.json) · [PCB DRC](evidence/pcb.json) · [逐脚核对](evidence/diff.json) · [规则](evidence/rules.json) · [网表](evidence/nets.csv) · [复核](evidence/reopened.json) · [对照](evidence/workbuddy.json) · [铜路](evidence/geometry.json) · [参考地](evidence/signal-review.json) · [阶段审查](evidence/stage-final-result.json)
