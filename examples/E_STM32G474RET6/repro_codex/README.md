# STM32G474 开发板

CERT-SCH / CERT-PCB、BOM、锁定坐标、供电、USB、晶振、丝印。

- 按题图重新分成 16 个功能区。分开两个 USB 口各自的 D+、D− 和 CC，接回 U5.45，修正 U3 稳压输出与编码器端子。45 × 70 mm，R3 圆角，4 个锁定安装孔。USB、UART 和晶振均在顶层，无换层过孔。
- BOM 的 57 个商品编号全部吻合。USB 商品编号 C2765186 的表内封装文字写 6PIN，器件描述与库封装为 16PIN，须以实物图核对。P1 的 3V 标记表示 +3V3。U5.28 VREF+ 只引至 H1.14，使用 ADC 前需确认外部基准。U7 的外伸及配壳待确认。
- 原理图无警告。
- USB 铜线总长 / 对层地铜投影缺口估计值，单位 mm。USB_D+ 13.66 / 2.22，USB_D- 7.93 / 3.54，USB_DM 26.30 / 2.45，USB_DP 25.62 / 3.21。含分支，不能作为端到端偏斜或 90 Ω 证明。
- 按节点整段检查，127 个直线图元加宽到 20 mil。保留 10 mil 的位置与相邻障碍见降宽记录。

检查了 279 个引脚项和 70 个非空网络。原理图 0 错误、0 个警告项，PCB 完整 DRC 0、飞线 0。仅供复核，未放行生产。

[工程](BoardCraft_E_Codex/BoardCraft_E_Codex.eprj3) · [原理图](E_SCH.gif) · [PCB](E_PCB.gif) · [全程](E_ALL.gif) · [原理图成图](evidence/schematic.png) · [PCB 成图](evidence/pcb.png) · [原理图 DRC](evidence/schematic.json) · [PCB DRC](evidence/pcb.json) · [逐脚核对](evidence/diff.json) · [规则](evidence/rules.json) · [网表](evidence/nets.csv) · [复核](evidence/reopened.json) · [对照](evidence/workbuddy.json) · [铜路](evidence/geometry.json) · [参考地](evidence/signal-review.json) · [阶段审查](evidence/stage-final-result.json) · [BOM 核对](evidence/bom.json) · [降宽位置](evidence/width.json)
