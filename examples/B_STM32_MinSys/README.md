# 例子 B · STM32F103C8T6 最小系统（进阶）

复用工程：`projects/STM32F103C8T6_MinSys_R1`（其实证副本已在 BoardCraft `evidence/`）。本例重点展示规则如何处理**全电源脚、去耦、SWD、DRC 纠错**。

> **状态（2026-12-13）：已实施原理图全程真实录制**——半离线模式新建本地 eprj3 工程 `BoardCraft_B_STM32_R1`，20 器件/5 分区/15 网名齐全，严格 DRC 0 error/0 短路；10 帧 GIF、工程快照（含 SHA256）、网表/DRC/器件清单证据均已归档。PCB 阶段另起一轮。详见 `全过程录制说明.md`。⚠️ 下方提示词是设计规范目标，与本轮实际状态（PCB 未做、标题栏 API 缺陷）的差异在说明中如实标注。

## 详细提示词（可直接复制）

```
你在嘉立创EDA专业版里，用规则驱动流程完成 STM32F103C8T6 最小系统，并把每一步真实画布留成证据。

一、场景与目标
- 功能：STM32F103C8T6 最小系统——5V 供电经 LDO 到 3.3V、8MHz HSE、NRST 复位、BOOT0、SWD 调试、USART1 经 CH340C 转 USB、片上 USB device 预留。
- 不做：样机实测、SI/PI、USB 信号完整性、PCB 制造规则；ONENETNAME 警告压零与 USB-C CC 下拉未落地要如实说明。

二、器件与依据
- U1 STM32F103C8T6；U2 AMS1117 5V→3.3V；Y1 8MHz + C1/C2 负载电容；U3 CH340C；
  J1 SWD 4P；J2/J3 USB-C；SW1 复位 + R3 上拉 + C7 滤波；R1 BOOT0 下拉；
  全 VDD/VSS/VBAT/VDDA/VSSA 去耦（每 VDD 100nF、VDDA 额外 1µF、入口 10µF）。
- 依据：ST DS5319 Rev19（§5.3 供电、§5.1.6 去耦、§5.3.6 HSE、§2.3.24 SWJ-DP）、AN4879（USB Upper 1.5kΩ）；逐项记页码。
- 电气计算：LDO 功耗 P=(5-3.3)×0.15=0.255W，θJA≈100°C/W→ΔT≈25.5°C；HSE 负载 CL=C1·C2/(C1+C2)+Cstray。

三、规则与约束
- HW-01~07 需求—计算—验收；SCH-01~34；PCB-L17 MCU 同层去耦；PCB-V07/V08/V09。
- 15 个关键网名：3V3/GND/5V/NRST/BOOT0/OSC_IN/OSC_OUT/SWDIO/SWCLK/UART1_TX/UART1_RX/USB_DP/USB_DM/USBFS_DP/USBFS_DM。
- 5 功能分区：POWER / CLK-RST / MCU / UART-USB / SWD-USBFS。

四、逐步操作（每步抓真实画布）
① 建立需求—依据—验收表（DESIGN_EVIDENCE），逐条列 PWR/CLK/RST/BOOT/DBG/UART/USB/SCH；截图 S1。
② 放件并按 5 分区布局（注意原理图 Y 轴向上增长，标题放 y 大端）；截图 S2。
③ 逐条连线 + 网名端点：全电源脚、NRST、BOOT0、SWD 4 线、USART1、USB device、去耦；截图 S3~S10。
④ 端点必须在 10 网格上；不同网名端点错开；删冗余 flag/port 避免全局短接；截图 S11。
⑤ 导出逐脚网表核对 15 网名齐全；截图 S12。
⑥ 原生 DRC（严格）：首轮记录真实短路 → 定位 → 修复 → 复检至 0 error / 0 短路；截图 S13~S15（含修复前后）。
⑦ PCB：板框与锁定对象不动；评估层数（两层可行则不默认四层）；MCU 同层去耦就近；截图 P1~P3。
⑧ 先非 GND 关键网络，再 GND 铺铜/缝合；电源 20mil、信号 10mil；截图 P4~P8。
⑨ PCB-V07 装配空间 + 逐电源脚供电/完整回地证据；规则门禁与 EDA DRC 分别通过（PCB-V08）；截图 P9~P10。

五、验收证据
- 15 网名齐全、逐脚网表一致；原理图 DRC 0 error/0 短路/11 warn（逐条分类）。
- 未验证：样机/电源纹波/SWD 连接/HSE 起振/串口回环/USB 枚举/温升；PCB 阶段规则与 SI/PI 未跑。
- 每步截图 + frames_manifest.json（操作/时间/工程快照哈希）。
```

## 需求—依据—验收映射

| 需求 | 依据 | 验收 |
|---|---|---|
| 全电源脚连接 | DS5319 §5.1.6 + SCH-28~34 | 逐脚网表含 VBAT/VDDA/VDD×3/VSSA/VSS×3 |
| 3V3/5V 短接消除 | 首轮 DRC GLOBALNETSHORTED 真实缺陷 | 删冗余端点、错开坐标、复检 0 短路 |
| SWD 4 线 | DS5319 §2.3.24 | PA13/PA14/NRST/GND/3V3 引出且逐脚一致 |
| 去耦 | PCB-L17 | C5 同层近 U 电源脚，实际铜路距离有记录 |

## 录制分镜

1. 标题 → 2. 需求表 S1 → 3. 分区 S2 → 4. 连线 S3~S12 → 5. DRC 纠错 S13~S15 → 6. PCB P1~P10 → 7. 结尾（15 网名 + DRC + 未验证）

## 能力边界

11 warn 为 ONENETNAME×8 + CHECKFLOATPIN×3，非致命且逐条解释；不把"DRC 零错误"等同于电气性能或样机通过。
