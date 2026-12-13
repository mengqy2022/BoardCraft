# 例子 B 设计依据与验证计划 — STM32F103C8T6 最小系统（真实录制版）

> 本文件是例子 B 真实录制工程 `BoardCraft_B_STM32_R1` 的需求—依据—验收映射（HW-01~07）。
> 录制基线：2026-12-13 半离线模式新建本地 eprj3 工程，唯一绘制页 Board1/Schematic1/P1。
> 设计/制造/样机三层分离；本轮只做原理图与 DRC，制造与样机项保持未验证。

## 需求—依据—验收映射

| 需求ID | 需求 | 依据（资料/版本/页码） | 验收方法 | 状态 |
|---|---|---|---|---|
| PWR-01 | 5V→3.3V 降压，输出 3.3V±3%，负载 0–150mA | ST DS5319 Rev19 §5.3 供电 2.0–3.6V；AMS1117-3.3 数据手册 | 原理图 U2 VIN=5V / VOUT=3V3；网表逐脚；样机阶段测电压纹波 | 原理图已连；样机未测 |
| PWR-02 | 全电源脚连接（VBAT/VDDA/VDD×3/VSSA/VSS×3） | DS5319 §5.1.6 去耦；SCH-28~34 | 逐脚网表含上述 9 脚，各接 3V3/GND | 待连线核对 |
| PWR-03 | 去耦：每 VDD 100nF、VDDA 额外 1µF、入口 10µF | DS5319 §5.1.6；PCB-L17（同层就近） | 去耦电容网表归属正确；PCB 阶段核距离 | 原理图待连；PCB 未做 |
| CLK-01 | HSE 8MHz，负载电容按晶振 CL 计算 | DS5319 §5.3.6 / Figure 24；晶振 ABLS-8.000MHZ CL=20pF；AN4879 USB 时钟 | OSC_IN/OSC_OUT 连 Y1 + C5/C6；样机测起振 | 待连；样机未测 |
| RST-01 | NRST 复位：SW1 + 上拉 + 滤波 | DS5319 NRST 脚（低有效） | NRST 网含 U1.7 / SW1 / R3 / C7 | 待连 |
| BOOT-01 | BOOT0 下拉 10k 到 GND | DS5319 BOOT0 启动配置 | BOOT0 网含 U1.BOOT0 / R1 / GND | 待连 |
| DBG-01 | SWD 4 线：SWDIO(PA13)/SWCLK(PA14)/NRST/GND/3V3 引出 | DS5319 §2.3.24 SWJ-DP | J1 排针逐脚网表一致 | 待连 |
| UART-01 | USART1 PA9(TX)/PA10(RX) 经 CH340C 转 USB | 用户要求；CH340C 数据手册 | UART1_TX/RX 网含 U1/U3 对应脚 | 待连 |
| USB-01 | 片上 USB device 预留：PA11(DM)/PA12(DP)，DP 1.5k 上拉、串 22Ω | AN4879 表3（F103 无内嵌 DP 上拉）；ST 社区答复 | USBFS_DP/DM 网；R2 1.5k 上拉位 | 待连（预留位） |
| SCH-01 | 5 功能分区，15 关键网名齐全 | SCH-01~34 | 画布分区可读；网表 15 网名逐项核对 | 待建 |
| DRC-01 | 严格 DRC：0 error / 0 短路，warn 逐条分类 | evidence-loop DRC 门禁 | sch_Drc.check(true) 结果 | 待跑 |

## 15 关键网名（验收清单）

3V3 / GND / 5V / NRST / BOOT0 / OSC_IN / OSC_OUT / SWDIO / SWCLK /
UART1_TX / UART1_RX / USB_DP / USB_DM / USBFS_DP / USBFS_DM

## 关键计算

- LDO 功耗：P=(5−3.3)×0.15A=0.255W；θJA≈100°C/W → ΔT≈25.5°C（无样机，未实测温升）。
- HSE 负载电容：CL = C5·C6/(C5+C6) + Cstray；采用 20pF 晶振，按数据手册选负载电容。
- F103 USB DP 上拉：外接 1.5kΩ 到 3V3（AN4879 表3，F102/103 无内嵌上拉）；预留位不宣称已实现枚举。

## 未验证（不宣称通过）

样机实测（电压纹波/SWD 连接/HSE 起振/串口回环/USB 枚举/BOOT 下载/温升）均未做；
USB-C CC 5.1k 下拉未落地；ONENETNAME 警告压零未做；PCB 阶段（布局/差分/地平面/制造规则）本轮不涉及，另起一轮。
标题栏明细表写入 API（`modifySchematicPageTitleBlock`）返回 true 但回读不生效，为本版本 EDA 缺陷，
已在画布信息块中如实呈现项目信息，不宣称标题栏已写入。
