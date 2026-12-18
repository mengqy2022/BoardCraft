# BoardCraft 参赛版 · 五例复现与对照

[运行可复核演示](../docs/评审指南.md) · [当前复核结果](../evidence/contest-audit/README.md) · [上游署名与许可](../docs/SOURCES.md) · [脚本及依赖边界](DEVELOPMENT.md)

**D 原样版禁止打样和上电。** U6.7 是 VSS/VSSA，源快照却把它接到 +3V3。保留对照版用于追踪原始错误，另附 U6 接地修正版。所有工程只供学习和工程审查。

[打开离线动图与工程索引](index.html) · [D 组对照结论](../examples/D_0_20mA/repro_codex/对照结论.md) · [D 组数据](../examples/D_0_20mA/repro_codex/对照结果.json)

使用独立 boardcraft-contest v1.0.0，嘉立创 EDA 专业版 4.1.128.eafc08c8，经 lceda-pro 原生 CLI 在半离线独立副本中执行。未调用 easyeda-api 或 Bridge。原项目与 WorkBuddy 成果保留。E 为考题复现学习用途，不是考试提交。

## 成品验收

| 案例 | 器件 | 引脚项 | 非空网 | 分框 | 原理图错误 / 警告 | PCB 错误 / 飞线 | 泪滴 | 回放帧 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 6 | 14 | 4 | 3 | 0 / 1 | 0 / 0 | 8 | 17 |
| B | 19 | 102 | 15 | 5 | 0 / 4 | 0 / 0 | 33 | 23 |
| C | 36 | 178 | 52 | 10 | 0 / 4 | 0 / 0 | 91 | 23 |
| D | 78 | 265 | 45 | 14 | 0 / 1 | 0 / 0 | 109 | 23 |
| E | 57 | 279 | 70 | 16 | 0 / 0 | 0 / 0 | 210 | 23 |
| D 修正 | 78 | 265 | 45 | 14 | 0 / 1 | 0 / 0 | 110 | 23 |

原理图按 error、fatal 计错。警告按 EDA 返回条目计，供应商属性一条可包含多个位号。单脚网络即使未引出也可能没有飞线。每例完成 WIRE 唯一网名、逐脚有网网络一致性、原生完整检查、初检后加线条泪滴、重铺、重开和飞线复查。

## WorkBuddy → 本轮

| 案例 | 铜层 | 铜线段 | 过孔 | 总线长 mm | 位置或方向变化 | 相同铜段 |
|---|---:|---:|---:|---:|---:|---:|
| A | 2 → 2 | 6 → 9 | 8 → 6 | 26.0 → 28.4 | 6 | 0 |
| B | 2 → 2 | 259 → 131 | 36 → 24 | 581.3 → 247.9 | 19 | 0 |
| C | 4 → 2 | 540 → 382 | 60 → 41 | 847.2 → 848.1 | 10 | 55 |
| D | 2 → 2 | 484 → 482 | 75 → 75 | 1015.0 → 1012.6 | 0 | 445 |
| E | 2 → 2 | 1183 → 789 | 177 → 128 | 2257.7 → 1740.7 | 49 | 0 |
| D 修正 | 2 → 2 | 484 → 483 | 75 → 75 | 1015.0 → 1015.7 | 1 | 438 |

两侧均从工程文件读取有效铜层上的直线，排除文档层、铺铜及过孔纵向长度。相同铜段指同层、同宽和相同端点。分段数受折角及导出格式影响，不作为性能评分。WorkBuddy E 历史报告为 46 网、16 项间距与 2 项连通错误、1 根飞线。其磁盘 PCB 有 40 个非空网络，两者属于不同快照。本次 E 按题图重建 70 网，不能将变化解释为同网表布线效率。

A、B、E 重排重布。C 基于原双层板，D 基于原始快照与 WorkBuddy 的几何复建，均做局部重设计。原始 D 对照保留位号坐标。未开展相同输入的独立盲测，未分别记录各轮耗时，无法从结果判定模型优劣。

## 使用与证据

解压全部文件后打开各目录的 .eprj3，保留同目录 sch/ 和 pcb/。按图纸分区、器件和连线逐组构造独立临时图页，原生画布截图合成 GIF。属于分步重建回放，帧间隔经过编排。原图哈希见 gif_frames/manifest.json，解码后帧校验见 evidence/gif-check.json。

工作区文档检查通过。各版本 inventory.json 和 rules.json 保留当时的逐器件、逐网、实际层数与阶段分类。旧记录中的 unbundled_profile_references 反映复现时的缺项，随后已在独立参赛版补齐参考文件。最新复核另存于 evidence/contest-audit 目录中。

**PCB-V07 阶段检查未通过。** 布线前未留存完整逐项门禁，本轮只能补做成品复核。stage-final.json 和 stage-final-result.json 明列每项状态。独立铜路检查按焊盘近似轮廓、导线、过孔和覆铜相交检索。形状投影缺口为复查线索。D 的 Q1、Q2 复合脚未见厂商确认，B、C、E 的部分 USB 走线对面缺少连续的地铜投影。没有验证全部器件的焊接工具间隙、MLCC 有效容量、载流温升、SI/PI、EMC、Gerber、钻孔与实物。**全部工程均未放行投板。**

## A · 5 V 按键指示灯

直流供电、极性、限流、按键与丝印。

- 6 个器件全部重排。J1 输入经 C1、C2 所在的电源节点送至 R1，按键闭合后 LED 亮。VCC 走 20 mil，两面 GND 铺铜。
- 在 5 V 输入、LED 正向压降假设 2 V 时，1 kΩ 限流电阻对应约 3 mA。LED 实际压降、按键内部接点和 J1 极性需按来料核实。
- 供应商属性待核对，涉及 J1。

[工程](../examples/A_Button_LED/repro_codex/BoardCraft_A_Codex/BoardCraft_A_Codex.eprj3) · [原理图](../examples/A_Button_LED/repro_codex/A_SCH.gif) · [PCB](../examples/A_Button_LED/repro_codex/A_PCB.gif) · [全程](../examples/A_Button_LED/repro_codex/A_ALL.gif) · [原理图成图](../examples/A_Button_LED/repro_codex/evidence/schematic.png) · [PCB 成图](../examples/A_Button_LED/repro_codex/evidence/pcb.png) · [原理图 DRC](../examples/A_Button_LED/repro_codex/evidence/schematic.json) · [PCB DRC](../examples/A_Button_LED/repro_codex/evidence/pcb.json) · [逐脚核对](../examples/A_Button_LED/repro_codex/evidence/diff.json) · [规则](../examples/A_Button_LED/repro_codex/evidence/rules.json) · [网表](../examples/A_Button_LED/repro_codex/evidence/nets.csv) · [复核](../examples/A_Button_LED/repro_codex/evidence/reopened.json) · [对照](../examples/A_Button_LED/repro_codex/evidence/workbuddy.json) · [铜路](../examples/A_Button_LED/repro_codex/evidence/geometry.json) · [参考地](../examples/A_Button_LED/repro_codex/evidence/signal-review.json) · [阶段审查](../examples/A_Button_LED/repro_codex/evidence/stage-final-result.json)

## B · STM32F103 最小系统

电源、复位、启动、晶振、SWD、USB 预留。

- 19 个器件重排重布。修复 C9 两脚悬空、SW1 漏接脚和复位下拉。R3 改为 10 kΩ 上拉，C5、C6 从 100 nF 调到 30 pF。按两只等值电容与 5 pF 杂散估算，等效负载约 20 pF，仍需匹配晶体实物。
- CH340C 仅保留 UART 侧连接。没有 USB 插座，USBFS_DM、USB_DP、USB_DM 各只有一个引脚。R2 为 5.1 kΩ，不能视为已完成 USB 全速上拉设计。J2 只有 SWDIO、SWCLK，调试还需共地及电压参考。
- 供应商属性待核对，涉及 J1、J2。
- USB 铜线总长 / 对层地铜投影缺口估计值，单位 mm。USBFS_DP 7.22 / 2.27。含分支，不能作为端到端偏斜或 90 Ω 证明。
- 按节点整段检查，23 个直线图元加宽到 20 mil。保留 10 mil 的位置与相邻障碍见降宽记录。

[工程](../examples/B_STM32_MinSys/repro_codex/BoardCraft_B_Codex/BoardCraft_B_Codex.eprj3) · [原理图](../examples/B_STM32_MinSys/repro_codex/B_SCH.gif) · [PCB](../examples/B_STM32_MinSys/repro_codex/B_PCB.gif) · [全程](../examples/B_STM32_MinSys/repro_codex/B_ALL.gif) · [原理图成图](../examples/B_STM32_MinSys/repro_codex/evidence/schematic.png) · [PCB 成图](../examples/B_STM32_MinSys/repro_codex/evidence/pcb.png) · [原理图 DRC](../examples/B_STM32_MinSys/repro_codex/evidence/schematic.json) · [PCB DRC](../examples/B_STM32_MinSys/repro_codex/evidence/pcb.json) · [逐脚核对](../examples/B_STM32_MinSys/repro_codex/evidence/diff.json) · [规则](../examples/B_STM32_MinSys/repro_codex/evidence/rules.json) · [网表](../examples/B_STM32_MinSys/repro_codex/evidence/nets.csv) · [复核](../examples/B_STM32_MinSys/repro_codex/evidence/reopened.json) · [对照](../examples/B_STM32_MinSys/repro_codex/evidence/workbuddy.json) · [铜路](../examples/B_STM32_MinSys/repro_codex/evidence/geometry.json) · [参考地](../examples/B_STM32_MinSys/repro_codex/evidence/signal-review.json) · [阶段审查](../examples/B_STM32_MinSys/repro_codex/evidence/stage-final-result.json) · [降宽位置](../examples/B_STM32_MinSys/repro_codex/evidence/width.json)

## C · GD32E230 双层开发板

双层可行性、USB 回流、双晶振、双面装配。

- 以原作者双层图和 PCB 为依据，恢复双层并保持 53.34 × 22.86 mm。移动底面 U2，重画 USB 与串口扇出，调整 +5V 过孔并增设回流地孔。相对原始双层板保留 352 段几何。
- 原图保留 PB2、PF6、PF7 单脚网。USB 正负线各换层一次，双层地面有投影缺口，32 kHz 网络还连接排针。部分 MCU 电容在背面。最小过孔为 18/12 mil，应核对环宽和厂商能力。
- 供应商属性待核对，涉及 USB1、LED1、LED2、SW1、U2、H1、H2、H3、H4。
- USB 铜线总长 / 对层地铜投影缺口估计值，单位 mm。USB_D+ 15.86 / 3.58，USB_D- 14.58 / 9.39。含分支，不能作为端到端偏斜或 90 Ω 证明。

[工程](../examples/C_GD32_4Layer/repro_codex/BoardCraft_C_Codex/BoardCraft_C_Codex.eprj3) · [原理图](../examples/C_GD32_4Layer/repro_codex/C_SCH.gif) · [PCB](../examples/C_GD32_4Layer/repro_codex/C_PCB.gif) · [全程](../examples/C_GD32_4Layer/repro_codex/C_ALL.gif) · [原理图成图](../examples/C_GD32_4Layer/repro_codex/evidence/schematic.png) · [PCB 成图](../examples/C_GD32_4Layer/repro_codex/evidence/pcb.png) · [原理图 DRC](../examples/C_GD32_4Layer/repro_codex/evidence/schematic.json) · [PCB DRC](../examples/C_GD32_4Layer/repro_codex/evidence/pcb.json) · [逐脚核对](../examples/C_GD32_4Layer/repro_codex/evidence/diff.json) · [规则](../examples/C_GD32_4Layer/repro_codex/evidence/rules.json) · [网表](../examples/C_GD32_4Layer/repro_codex/evidence/nets.csv) · [复核](../examples/C_GD32_4Layer/repro_codex/evidence/reopened.json) · [对照](../examples/C_GD32_4Layer/repro_codex/evidence/workbuddy.json) · [铜路](../examples/C_GD32_4Layer/repro_codex/evidence/geometry.json) · [参考地](../examples/C_GD32_4Layer/repro_codex/evidence/signal-review.json) · [阶段审查](../examples/C_GD32_4Layer/repro_codex/evidence/stage-final-result.json)

## D · 0–20 mA 电流输出 · 原样对照

升压换流、运放反馈、ADC、输出级、晶振与 USB。

- 严禁打样或上电。原理图和原板快照均把 STM32G071C8T6 的 U6.7 标为 VSS/VSSA 并接到 +3V3。逐脚复现仍能通过 DRC。
- 保留原始 78 个器件坐标、265 个引脚项和 45 个网络。重画功能框和网标，局部重布 USB 与 VBUS。38 项引脚网名与 WorkBuddy 不同，按网络所含引脚集合比较，拓扑无变化。请优先审阅下方 U6 修正版。
- 供应商属性待核对，涉及 U3、R14、R17、R18、R19、R20。
- USB 铜线总长 / 对层地铜投影缺口估计值，单位 mm。USB_D+ 7.92 / 0.00，USB_D- 12.23 / 0.00。含分支，不能作为端到端偏斜或 90 Ω 证明。

[工程](../examples/D_0_20mA/repro_codex/BoardCraft_D_Codex/BoardCraft_D_Codex.eprj3) · [原理图](../examples/D_0_20mA/repro_codex/D_SCH.gif) · [PCB](../examples/D_0_20mA/repro_codex/D_PCB.gif) · [全程](../examples/D_0_20mA/repro_codex/D_ALL.gif) · [原理图成图](../examples/D_0_20mA/repro_codex/evidence/schematic.png) · [PCB 成图](../examples/D_0_20mA/repro_codex/evidence/pcb.png) · [原理图 DRC](../examples/D_0_20mA/repro_codex/evidence/schematic.json) · [PCB DRC](../examples/D_0_20mA/repro_codex/evidence/pcb.json) · [逐脚核对](../examples/D_0_20mA/repro_codex/evidence/diff.json) · [规则](../examples/D_0_20mA/repro_codex/evidence/rules.json) · [网表](../examples/D_0_20mA/repro_codex/evidence/nets.csv) · [复核](../examples/D_0_20mA/repro_codex/evidence/reopened.json) · [对照](../examples/D_0_20mA/repro_codex/evidence/workbuddy.json) · [铜路](../examples/D_0_20mA/repro_codex/evidence/geometry.json) · [参考地](../examples/D_0_20mA/repro_codex/evidence/signal-review.json) · [阶段审查](../examples/D_0_20mA/repro_codex/evidence/stage-final-result.json)

## E · STM32G474 开发板

CERT-SCH / CERT-PCB、BOM、锁定坐标、供电、USB、晶振、丝印。

- 按题图重新分成 16 个功能区。分开两个 USB 口各自的 D+、D− 和 CC，接回 U5.45，修正 U3 稳压输出与编码器端子。45 × 70 mm，R3 圆角，4 个锁定安装孔。USB、UART 和晶振均在顶层，无换层过孔。
- BOM 的 57 个商品编号全部吻合。USB 商品编号 C2765186 的表内封装文字写 6PIN，器件描述与库封装为 16PIN，须以实物图核对。P1 的 3V 标记表示 +3V3。U5.28 VREF+ 只引至 H1.14，使用 ADC 前需确认外部基准。U7 的外伸及配壳待确认。
- 原理图无警告。
- USB 铜线总长 / 对层地铜投影缺口估计值，单位 mm。USB_D+ 13.66 / 2.22，USB_D- 7.93 / 3.54，USB_DM 26.30 / 2.45，USB_DP 25.62 / 3.21。含分支，不能作为端到端偏斜或 90 Ω 证明。
- 按节点整段检查，127 个直线图元加宽到 20 mil。保留 10 mil 的位置与相邻障碍见降宽记录。

[工程](../examples/E_STM32G474RET6/repro_codex/BoardCraft_E_Codex/BoardCraft_E_Codex.eprj3) · [原理图](../examples/E_STM32G474RET6/repro_codex/E_SCH.gif) · [PCB](../examples/E_STM32G474RET6/repro_codex/E_PCB.gif) · [全程](../examples/E_STM32G474RET6/repro_codex/E_ALL.gif) · [原理图成图](../examples/E_STM32G474RET6/repro_codex/evidence/schematic.png) · [PCB 成图](../examples/E_STM32G474RET6/repro_codex/evidence/pcb.png) · [原理图 DRC](../examples/E_STM32G474RET6/repro_codex/evidence/schematic.json) · [PCB DRC](../examples/E_STM32G474RET6/repro_codex/evidence/pcb.json) · [逐脚核对](../examples/E_STM32G474RET6/repro_codex/evidence/diff.json) · [规则](../examples/E_STM32G474RET6/repro_codex/evidence/rules.json) · [网表](../examples/E_STM32G474RET6/repro_codex/evidence/nets.csv) · [复核](../examples/E_STM32G474RET6/repro_codex/evidence/reopened.json) · [对照](../examples/E_STM32G474RET6/repro_codex/evidence/workbuddy.json) · [铜路](../examples/E_STM32G474RET6/repro_codex/evidence/geometry.json) · [参考地](../examples/E_STM32G474RET6/repro_codex/evidence/signal-review.json) · [阶段审查](../examples/E_STM32G474RET6/repro_codex/evidence/stage-final-result.json) · [BOM 核对](../examples/E_STM32G474RET6/repro_codex/evidence/bom.json) · [降宽位置](../examples/E_STM32G474RET6/repro_codex/evidence/width.json)

## D 修正 · 0–20 mA 电流输出 · U6 修正版

承接 D 的检查项，另查 U6 地脚和 C17 回路。

- 从 D 单独派生。原图与 PCB 同步将 U6.7 改为 GND，并接附近地过孔。只移动 C17，100 nF 正端至 U6.6 的焊盘中心距由 7.621 mm 降至 1.821 mm。铜对象检查可追溯 C17.2 到 U6.7 的回地路径。
- 与原图相比只有 U6.7 一处网名差异，单列评估。Q1、Q2 各有同号 2 脚双图元相交，须核对厂商复合焊盘。0–20 mA 精度、输出合规电压、短路保护和负载温升均未实测。
- 供应商属性待核对，涉及 U3、R14、R17、R18、R19、R20。
- USB 铜线总长 / 对层地铜投影缺口估计值，单位 mm。USB_D+ 7.92 / 0.00，USB_D- 12.23 / 0.00。含分支，不能作为端到端偏斜或 90 Ω 证明。

[工程](../examples/D_0_20mA/repro_codex/U6_GND/BoardCraft_D_U6_GND/BoardCraft_D_U6_GND.eprj3) · [原理图](../examples/D_0_20mA/repro_codex/U6_GND/D_SCH.gif) · [PCB](../examples/D_0_20mA/repro_codex/U6_GND/D_PCB.gif) · [全程](../examples/D_0_20mA/repro_codex/U6_GND/D_ALL.gif) · [原理图成图](../examples/D_0_20mA/repro_codex/U6_GND/evidence/schematic.png) · [PCB 成图](../examples/D_0_20mA/repro_codex/U6_GND/evidence/pcb.png) · [原理图 DRC](../examples/D_0_20mA/repro_codex/U6_GND/evidence/schematic.json) · [PCB DRC](../examples/D_0_20mA/repro_codex/U6_GND/evidence/pcb.json) · [逐脚核对](../examples/D_0_20mA/repro_codex/U6_GND/evidence/diff.json) · [规则](../examples/D_0_20mA/repro_codex/U6_GND/evidence/rules.json) · [网表](../examples/D_0_20mA/repro_codex/U6_GND/evidence/nets.csv) · [复核](../examples/D_0_20mA/repro_codex/U6_GND/evidence/reopened.json) · [对照](../examples/D_0_20mA/repro_codex/U6_GND/evidence/workbuddy.json) · [铜路](../examples/D_0_20mA/repro_codex/U6_GND/evidence/geometry.json) · [参考地](../examples/D_0_20mA/repro_codex/U6_GND/evidence/signal-review.json) · [阶段审查](../examples/D_0_20mA/repro_codex/U6_GND/evidence/stage-final-result.json)
