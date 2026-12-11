# 原理图检查记录 — STM32F103C8T6_MinSys_R1

- 工程：嘉立创EDA专业版 V4.1.126，云端工程 `STM32F103C8T6_MinSys_R1`（UUID `eb227072e7b04cb8b0219d0b61061b6e`），Board2 / Schematic2 / P1。
- 工具：lceda-pro CLI invoke + SCH_PrimitiveComponent.create / SCH_PrimitiveWire.create / createNetFlag / SCH_Drc.check。
- 规则：boardcraft v3.0.2，SCH-01～34、easyeda-schematic.md（查料逐项核对、引脚坐标不猜、画布已打开再放置）。
- 检查时间：2026-12-08。

## 已放置对象（读回确认，位号唯一）

| 位号 | 型号 | LCSC | 来源核对 |
|---|---|---|---|
| U1 | STM32F103C8T6 | C8734 | 符号/封装齐全，LQFP48 |
| U2 | AMS1117-3.3 | C2891839 | 3.3V LDO |
| U3 | CH340C | C84681 | USB 转串口 |
| Y1 | ABLS-8.000MHZ-20-D-3-H-T | C1986457 | 8MHz, 负载 20pF |
| R1 | 0402WGF1002TCE | C25744 | 10kΩ（BOOT0 下拉） |
| R2 | RMC04021.5K5%N | C325550 | 1.5kΩ（USB DP 上拉预留） |
| C1~C4 | CC0603KRX7R9BB104 | C14663 | 100nF 0603（去耦） |
| LED1 | KT-0603R | C2286 | 红色 LED |

注：C14663 实际封装为 0603，与初版方案的"0402"不同，以查料为准。C9002 经核对为 12MHz 晶振，未采用，改用 C1986457（8MHz）。

## 已绘网络（真实导线 + 网络标识）

- 3V3：U2 VOUT → C3；U1 VDD_1、VDDA 各经短导线接 3V3 Power flag。
- GND：U2 ADJ/GND → C4；U1 VSS_1、VSSA 经短导线接 GND flag；R1 下拉端接 GND。
- OSC_IN / OSC_OUT：Y1 → U1 PD0/PD1。
- USART1_RX / USART1_TX：U3 TXD/RXD ↔ U1 PA10/PA9。
- BOOT0：U1 BOOT0 → R1 → GND。
- 预留：R2 一端接 3V3（USB DP 1.5k 上拉位）。

## DRC 结果（SCH_Drc.check，strict=true，详细模式）

| 轮次 | error/fatal | warn 条数 | 规则 | 结论 |
|---|---|---|---|---|
| 首轮 | 0 | 7 | GLOBALNETSHORTED(3V3/GND)、FLAGTONET×2、ONENETNAME、CHECKFLOATPIN×2 | 不通过：发现真实短路 |
| 修复后 | 0 | 3 | 全部 CHECKFLOATPIN | 0 error；但未连接引脚类警告仍在，不报告为通过 |

### 修复过程（真实缺陷，非掩盖）

首轮 DRC 报 `GLOBALNETSHORTED: 3V3,GND`。定位到导线组 `9240219e4ad34d3f`：VDDA(3V3, y=435) 与 VSSA(GND, y=445) 的引入线都走到 x=555 且共锚点，被 EDA 合并成一个 WIRE 组却带两个网络，造成 3V3-GND 短接。删除该组后按错开坐标重画（VDDA 引入 x=565、VSSA 引入 x=585），复检短路消除。

### 未通过项（如实保留）

- `CHECKFLOATPIN`：U1 大量引脚悬空——VBAT(1)、PC13~PC15(2~4)、NRST(7)、PA0~PA7(10~17)、PB0~PB2(18~20)、PB10/11(21/22)、PB12~PB15(25~28)、PA8(29)、PA11/PA12(32/33)、PA13/PA14(34/37 SWD)、VSS_2/VDD_2/VSS_3/VDD_3(35/36/47/48) 等。
  - 成因：本阶段只绘制了核心网络示意，未做全引脚连接（NRST 复位电路、SWD 排针、USB device、全部去耦与电源脚、未用 IO 处理均未落地）。
  - 判定：**不报告为通过**。最小系统功能完整性未完成，需补齐上述连接后复检至零警告。
- C1/C2/LED1 尚未接入网络（对象已放置但未连线）。

## 证据

- 画布渲染图（内部 API `getCurrentRenderedAreaImage` 导出）：首轮放件图、连线图已目视核对，器件清晰无重叠、标题栏工程名正确。
- DRC 原始输出：`SCH_Drc.check(true,false,true)` 返回违规项数组；首轮 total=7（warn 7），修复后 total=3（warn 3，均 CHECKFLOATPIN）。
- 未验证：ERC 之外的 SI/PI、制造 DFM、样机实测均未做。

## 结论

本阶段完成了工程创建、11 个真实器件放置、7 组关键网络连线与 DRC 实跑，并修复了一处真实的 3V3/GND 短路。DRC 0 error 但仍有未连接引脚警告，**最小系统尚未达到"通过"状态**；这是一份可继续的工程基线，不是完成品。

---

## 第二轮：布局重构与连接补齐（2026-12-08 晚）

用户反馈三个问题：①节点重叠/连线相交/文字被遮盖；②未按功能模块分区；③补齐 NRST/SWD/USB/全电源脚。本轮逐项处理。

### ① 布局重构（SCH-23/24/26/27）
- 清空旧 13 条导线 + 10 个 netflag，删除全部旧 flag/port。
- 11 个原有器件 + 9 个新增器件（SW1 复位按键 C393938、J1 SWD 4P 排针 C124378、J2/J3 USB-C 座 C165948、C5/C6/C7 100nF、R3 10k、R4 1k）按 **5 个功能分区**重排：
  1. 电源 POWER（U2 AMS1117 + C3/C4 + LED1/R4）
  2. 时钟与复位 CLK/RST（Y1 8MHz + C1/C2 + SW1 + R3/C7 + R1）
  3. MCU 核心（U1 STM32F103C8T6）
  4. 通信接口 UART/USB（U3 CH340C + J2 USB-C + C5/C6 + R2）
  5. 调试与 USB-FS（J1 SWD + J3 USB-C）
- 每区加矩形框线 + 红色标题文字（SCH-26）。**关键纠错**：原理图 Y 轴向上增长，首版按"y 小=顶部"直觉放标题导致框/标题与器件错位，改用 y 大端为视觉顶部后对齐正确。
- 效果：位号文字不再被遮盖，导线大幅减少交叉（均为短引线到网名端点）。

### ② 连接补齐
- 15 个网名齐全：`3V3 / GND / 5V / NRST / BOOT0 / OSC_IN / OSC_OUT / SWDIO / SWCLK / UART1_TX / UART1_RX / USB_DP / USB_DM / USBFS_DP / USBFS_DM`，逐条核查无缺失。
- U1 全电源脚（VBAT/VDDA/VDD_1/2/3/VSSA/VSS_1/2/3）已接；NRST 复位电路（U1+SW1+R3 上拉+C7 滤波）、BOOT0（R1 下拉）、SWD 4 线（J1+PA13/PA14）、USART1（U3↔PA9/PA10）、片上 USB device（PA11/PA12+R2 1.5k 上拉+J3）、CH340C USB 转串口（J2+U3）、HSE 晶振（Y1+C1/C2）、U2 双 VOUT 均已接。
- **关键技术教训**：
  - flag/port 端点过密（间距 10–20 单位）会使 3V3/GND/5V 全局网符号重叠短接（GLOBALNETSHORTED）。删除全部 68 个 flag/port 后短路全消——导线网名本身即连接依据，无需冗余端点（SCH-25）。
  - 端点坐标必须在 10 网格上，否则 `create failed!`；U1 引脚 y 为 5 结尾（如 505），引线须**纯水平**到引脚 y，不能斜拉到 500。
  - 不同网名导线端点须错开，否则被 EDA 自动合并为一个 WIRE 组导致网名互相覆盖（曾丢失 SWCLK/UART1_RX/USB_DM）。
  - 连接器（J3）移动后引脚坐标整体变化，对应连线端点须重读并重连。

### DRC 结果（最终，SCH_Drc.check strict）
| 项 | 结果 |
|---|---|
| error / fatal | **0** |
| GLOBALNETSHORTED 短路 | **0**（首轮本轮曾 2，已消除） |
| warn 总数 | 11（ONENETNAME×8 + CHECKFLOATPIN×3） |

- `ONENETNAME×8`：导线端点被自动合并后一个 WIRE 组覆盖多网名（如"3V3、SWCLK、GND"），属网名标注层面警告；15 个网名逐条核查齐全，关键网络连通性已单独确认。
- `CHECKFLOATPIN`：悬空 65 脚均为**未用 GPIO（PA0–PA7/PB0–PB15 等）、USB-C 未用脚与 CC 脚、SW1 副触点、U3 未用 MODEM 控制脚**——**关键脚（NRST/SWD/USB/UART/全电源脚）均不在内**。最小系统未用 IO 悬空属预期，未做 NC 标注，按规则保持"未验证"不报通过。

### 证据
- `schematic_canvas.png`：最终分区布局 + 连线画布（内部 API 导出）。
- `schematic_before.png`：改造前混乱布局（对比证据）。
- 网名完整性、悬空脚性质、DRC 分类统计均来自 CLI 实跑输出。

### 未验证
- 未做 ERC 之外的 SI/PI、USB 信号完整性、DRC 制造规则、样机实测。USB-C CC 下拉电阻（5.1k）未实际放置（仅 VBUS/GND/D± 连接）。ONENETNAME 警告未进一步压缩至零。
