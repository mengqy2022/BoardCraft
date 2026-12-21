# B R2 · STM32F103 最小系统

[晶振、稳压与铜路计算](ELECTRICAL.md) · [交互电气评审](../../review/b-electrical.html) · [打开工程目录](BoardCraft_B_R2/) · [原理图](evidence/schematic.png) · [PCB](evidence/pcb.png) · [23 项 BOM](bom.csv) · [拖动对比](../../review/b-revision.html) · [逐项测量](evidence/comparison.json)

**仅供设计评审，暂缓投板。** 完整复制 `BoardCraft_B_R2` 目录，用嘉立创 EDA 专业版打开 [BoardCraft_B_R2.eprj3](BoardCraft_B_R2/BoardCraft_B_R2.eprj3)，查看 Main / P1 和 PCB1。原 [B 工程](../B_STM32_MinSys/repro_codex/README.md) 仍可独立打开。两个版本使用不同的板、原理图、图页和 PCB 文档标识。

J1 接入 5 V，U2（AMS1117-3.3）为 U1（STM32F103C8T6）和 U3（CH340C）提供 3V3。Y1 是 8 MHz 无源晶体，SW1 复位。**当前没有 USB 插座，无法直接插线使用 USB 转串口。** J2 仅引出 SWDIO 和 SWCLK，调试还需接公共地，并按探针要求接目标电压参考。上电前须独立核对接口和电源设计。

## 先比较铜路

![原版、试布、R2 三个真实保存阶段](B_PCB.gif)

动图来自原 B、[试布](evidence/trial-pcb.png)和 R2 的同尺度截图。试布只保留[板文件](evidence/trial.epcb2)与核对证据，用于复现问题。它的 [PCB DRC 与飞线均为零](evidence/trial-pcb.json)，但 C1、C2、C4、C12 的正端焊盘都存在绕行铜路。R2 调整了分支和过孔，8 个指定位置全部符合本板的供电路径约束。

| 比较对象 | 原 B | B R2 |
| --- | ---: | ---: |
| 板框 / 铜层 | 55.88 × 35.56 mm / 2 | 同左 |
| 器件 / 网络 / 逻辑脚 | 19 / 15 / 102 | 23 / 15 / 110 |
| 3V3 所有直线图元总长，含分支 | 73.547 mm | 113.589 mm |
| 全板过孔 | 24 | 29，试布为 28 |
| C1.1 与 U1.48 铜边距 | 0.26353 mm | 0.53741 mm |
| NRST 走线总长 | 42.860 mm | 32.512 mm |
| OSC_IN / OSC_OUT 线中心投影缺地长度 | 1.5547 / 0.9703 mm | 0 / 0 mm |
| Y1 单焊盘 / 中心距 | 5.5 × 1.4 / 9.0 mm | 5.6 × 2.1 / 9.5 mm |

J1、J2、SW1、三颗 IC 的位置、朝向和层面不变，保留全部原有逻辑脚网络。3V3 总线长和过孔数量有所增加，单支路压降需要按实际电流与回路核算。5V 使用 20 mil，3V3 与 GND 直线图元使用 10 或 20 mil。仍需逐段复核降宽理由、最窄有效铜宽、载流及温升。468 对同网焊盘未接触，最近铜边距 0.39514 mm。23 个位号均为 Arial，包络初筛不能代替器件外形与 1:1 丝印复核。

## 去耦与晶振

![原 B 和 B R2 原理图阶段截图](B_SCH.gif)

所有去耦电容都并联至 GND。表中箭头表示电源铜路经过正端焊盘的顺序。新增 C10 至 C13，C4 从 100 nF 改为 10 nF。

| 受电端 | 检查的焊盘顺序 | 局部回地核对点 |
| --- | --- | --- |
| U1.48 VDD_3 | C12 4.7 µF → C1 100 nF | U1.47 |
| U1.24、U1.36 | C2、C3 各 100 nF，分别就近供电 | U1.23、U1.35 |
| U1.9 VDDA | C13 1 µF → C4 10 nF | U1.8 |
| U1.1 VBAT | C10 100 nF，无独立电池 | 以邻近 U1.47 为核对点，VBAT 无专用地脚 |
| U3.16 VCC | C11 100 nF，V3 随 VCC 接 3V3 | U3.1 |

[检查器](../../tools/b_revision.py)先验证 U2.4 到所有目标支路连通，再在内存的 3V3 铜模型中逐个剪去指定正端焊盘区域，包含覆盖它的线和泪滴。若负载仍可达，则存在绕行。原始断供直接报错。模型只适用于本板的离散供电支路，不适用于电源平面或任意拓扑。它与实物拆掉电容的效果不同，无法量化高频去耦效果。另有 10 组局部供电与回地路径记录，含 U2 输入 C8 和输出 C9，详见 `comparison.json` 的 `paths`。

Y1.2 在原 B 误标为 GND，项目符号改为端子 2，仍接 OSC_OUT。按[厂商图纸配置](../../profiles/b-abls.json)复核两块焊盘。NRST 绕开晶振，顶层局部不铺铜，两条振荡线同层、无信号过孔。按底面 GND 铺铜多边形计算，两条线全宽投影缺失面积均为 0 mm²。该结果不包含实际阻抗、起振或 EMC 测量。

**C5/C6 暂留 30 pF。** 两只等值电容的串联等效为 15 pF，计入约 5 pF 杂散时才达到 Y1 的 20 pF 标称负载。30 pF 超出 ST 给出的常见 5–25 pF 范围，实际寄生、晶体驱动功率、负阻裕量、频偏及温压边界起振均待核。

## 检查与限制

- 嘉立创专业版 4.1.128 原生 CLI 读回 [原理图](evidence/schematic.json) 0 错误、4 警告。USBFS_DM、USB_DM、USB_DP 各只有一个端点，另有 J1、J2、Y1 合并的供应商属性警告。项目专用 Y1 与供应商库存在差异。保留警告供人工确认。
- [首次 DRC](evidence/first_pass.json) 和飞线均为零，之后添加 38 处泪滴、重铺并[复查](evidence/pcb.json)。[独立副本重开](evidence/reopened.json)后仍为零，110 个逻辑脚与器件身份一致。重铺后的[两层铜区几何对称差](evidence/reopen-geometry.json)均为零。
- [工作区规则入口](evidence/gate.json)通过。[阶段审查](evidence/stage-final.json)仍阻断。历史布局阶段缺少独立快照，不事后补签。装配外形、MLCC 直流偏压、LDO 稳定性、最大负载、压降、温升、调试接口和实测等仍须复核。

在仓库或完整评审包根目录运行。第一组命令只读取归档，最后一条使用已安装的 `lceda-pro` 对五份工程逐一重开，输出目录须存在且 ZIP 和同名 JSON 须使用新文件名。

```sh
python -m pip install Pillow "shapely>=2,<3"
python tools/b_revision.py --check
python tests/test_b_revision.py
python tools/handoff.py ../Boards.zip
```

## 查阅的原始资料

| 资料与页码 | 本次采用的依据 |
| --- | --- |
| [Abracon ABLS 450669 Rev AD](https://abracon.com/Resonators/ABLS.pdf) 第 1–3 页 | 料号 ABLS-8.000MHZ-20-D-3-H-T，负载和第 3 页两端子推荐焊盘 |
| [ST DS5319 Rev 18](https://atta.szlcsc.com/upload/public/pdf/source/20220812/8363ACEC51AD55ECEB84799464F7CB85.pdf) 第 36 页图 14、第 53 页图 24 | 供电旁路与 HSE 负载，按 LQFP48 的三个 VDD 配置 |
| [ST RM0008 Rev 9](https://www.keil.com/dd/docs/datashts/st/stm32f10xxx.pdf) 第 54 页 §4.1.2 | 无电池时 VBAT 接 VDD 并就地 100 nF 旁路 |
| [WCH CH340 手册（一）](https://atta.szlcsc.com/upload/public/pdf/source/20250604/33626338A5406B1E2A8163A86C0531AF.pdf) 第 3 页 §5.1、第 6 页 §7.1 | 3.3 V 工作模式 V3 与 VCC 相连、电源近脚 0.1 µF 去耦 |
