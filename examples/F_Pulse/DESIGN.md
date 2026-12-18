# Pulse R1 设计输入与验收边界

Pulse 是为 BoardCraft 参赛版独立设计的桌面温度指示板。以 5 V 供电，旋转跳线或外部时钟均不需要。使用嘉立创官方器件库，电路、引脚分配、板框、布局和走线独立设计。可编程行为是目标，未烧录的板不会自行测温或亮灯。

| 需求 | 设计与检查 | 样机验收 |
|---|---|---|
| F01 供电 | 仅接标准 5 V USB-C 电源，工作输入 4.75–5.25 V。独立 CC 下拉各 5.1 kΩ。D1/D2 只保护 CC。无 PD、无数据、无 VBUS 过压保护。 | 首次限流 100 mA，不接外设。测 U1.1、U1.5、U2.9 和各 VDD，上电及插拔期间记录峰值。禁止外部 3V3 反灌。 |
| F02 采样 | PA0 采 R5/RT1，中点 C13 低通。0–50 °C 为演示范围，25 °C 为标称值。 | 在 0/25/50 °C 恒温点与参考温度计对照。NTC 远离 U1 和 LED，需测自热和板温偏差。 |
| F03 交互 | SW1→PB0、SW2→PA6，启用内部上拉，低有效。PA8 红、PB15 绿、PA9 蓝，每路串 560 Ω，公共阴极接地。 | 下载固件后短按调整阈值，检查按键消抖、RGB 亮度和低电平。红光应先独立验证。 |
| F04 联动 | J1 地/SDA/SCL/3V3，PB7/PB6。J2 地/SWCLK/SWDIO/VTref，PA14/PA13。J3 地/TX/RX/3V3，PA2/PA3。 | 只接 3.3 V 逻辑。J2 最后一脚给调试器采样。J3 TX 接接收端。合计外供建议 ≤20 mA，包含在整板预算内。 |
| F05 机械 | 55.88 × 45.72 mm，双面刚板，拟用 1.6 mm、外铜 1 oz。四个 Ø3.2 mm 非金属化孔，中心距相邻边 3.6068 mm。连接器位置及板框锁定。 | 桌面裸板，Ø6 mm 以内绝缘柱。实物试插，核对螺钉头、插座高度和外伸量。无外壳适配承诺。 |

## 设计审查依据

- [STM32F103x8/xB DS5319 Rev 18](https://datasheet.lcsc.com/datasheet/pdf/ac66debd4c13334db1d28037926f8881.pdf) 第 26–33 页引脚表、第 36 页图 14。使用 HSI 和内部复位，BOOT0 经 R4 下拉，NRST 配 R3 和 C11。C5/6/7 各 100 nF 对 VDD1/2/3，C12 为 VDD3 的 4.7 µF，C8 对 VBAT。VDDA 对 VSSA 并联 C9 10 nF、C10 1 µF 和 C14 100 nF。每个高频支路优先短回路，电容并联，电源分支在电容焊盘处引出。
- [Diodes AP2112](https://www.diodes.com/assets/Datasheets/AP2112.pdf) 第 1–3、8 页。输入 C1 4.7 µF 与 C2 100 nF，输出 C3 10 µF 与 C4 100 nF。按输入输出各需保留 1 µF 校核，采购须复查直流偏压和温度降容。3V3 总负载预算 80 mA，预留输入总电流 100 mA。以 5.25 V、3.23 V、80 mA 以及 1 mA 静态功耗余量估算约 167 mW，按 SOT25 184 °C/W 粗估温升 31 °C。环境 50 °C 时约 81 °C，板上实测仍需确认，不能按芯片最大输出额定值给外设供电。
- [Murata R44E](https://datasheet.lcsc.com/datasheet/pdf/d3311229bbd8423e9b8e18a78c95060b.pdf) 第 12 页。NCP18XH103F03RB 在 25 °C 标称 10 kΩ，B25/50 为 3380 K。25 °C 时 165 µA、约 272 µW，分压约 1.65 V，等效 5 kΩ 配 100 nF 的时间常数约 0.5 ms。建议 ADC 长采样时间，启动等待 ≥10 ms，电压比按同源 VDDA 计算。B 值模型用于演示，精密测温需标定。
- [XKB TS-1187A](https://datasheet.lcsc.com/datasheet/pdf/56c8799ae5193945a16a1ffbe378246a.pdf) 第 1 页 A/B 常通，C/D 常通。按键闭合接地。[XL-5050RGBC](https://datasheet.lcsc.com/datasheet/pdf/c7b4bb8841da5973ba31f9cd1a1b23d8.pdf) 第 2–4 页。即使负载压降按零估算，单支路 3.37 V / 554 Ω 约 6.1 mA。蓝绿光在 3.3 V 低电流下的可见度需实测。
- [USB-C 6P](https://datasheet.lcsc.com/datasheet/pdf/26d9c5bff410f020782d77a1fd4062b2.pdf) 第 1 页，四个屏蔽焊脚同接 GND。[TECH PUBLIC TPESD5V0D5](https://datasheet.lcsc.com/datasheet/pdf/a0a7046467c89b51770b4a9676cff7c0.pdf) 第 1–2 页，阴极接 CC，阳极回地。无整板 ESD 测试结论。
- [嘉立创制造能力](https://jlcpcb.com/capabilities/pcb-capabilities)。项目约束为间距 ≥6 mil、信号 ≥8 mil、供电和地默认 20 mil、局部受限段 10 mil、过孔 24/12 mil。装配按回流焊及细尖返修，器件间保守矩形净距目标 ≥0.70 mm，螺丝头按 Ø6.096 mm 包络。独立焊盘间隙逐对检查。板边接口本体允许朝外伸出，焊盘必须在板内。工厂 DFM、阻焊桥、钢网及最终物料以投产前确认为准。

## 两层选择及试布

低速 GPIO、USART2、短线 I²C 与 SWD，ADC 单端，没有板载开关电源、外接晶体、差分对或 RF。顶部放置和主走线，底部主要保留 GND 及必要跨接。SWD 首调 ≤1 MHz，I²C 100 kHz，UART 首调 9600。按 5.1 kΩ、100 pF 估算 I²C 上升时间约 432 ns，目标低于 1 µs。时钟频率不能代替边沿检查。样机上测上升沿、过冲及 ADC 静态噪声。

布局阶段只验证关键电源脚到本地旁路的 10 mil 直线试布和相邻接地孔的可达空间。候选孔独立计算，不代表已放置。最终逐项检查真实铜路。增加至四层有助于参考平面连续性，但增加制造成本，当前没有使双层不可行的通道约束。
