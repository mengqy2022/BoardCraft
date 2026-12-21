# B R2 · 晶振、稳压器与供电复核

[交互评审](../../review/b-electrical.html) · [原生工程说明](README.md) · [输入和资料摘要](../../profiles/b-electrical.json) · [逐段结果](evidence/electrical.json) · [本轮专业版记录](evidence/electrical-cli.json) · [规则入口](evidence/electrical-gate.json)

**结论为暂缓投板。** 本轮只读原生工程，未替换物料或重布线。专业版 4.1.128 在临时副本重新铺铜，复查 110 个逻辑脚、PCB DRC 和飞线。原理图保留三条 USB 单脚网和一条供应商属性警告，PCB 0 错误、0 飞线。旧版阶段签核缺口仍见[终检记录](evidence/stage-final.json)。

## 先试三个工况

1. 在「稳压器温升」将 500 mA 改为 100 mA。对比同一输入和环境下的耗散。板上实际工作电流尚未测量。
2. 在「晶振负载」保持 C5、C6 为 30 pF，将寄生从 5 pF 改为 10 pF。再选择 20 pF 比较。候选均仅供计算。
3. 在「供电铜路」切换 U1.9 和 U1.36。黄色为顶层，青色为底层，空心圆标出换层。此处电流只施加于选中端点。禁止由页面假设值推断芯片允许电流。

![评审页面实录，六个工况](../../review/b-electrical.gif)

## 1　晶振负载和起振条件分开评估

板上 U1 为 STM32F103C8T6，Y1 为 ABLS-8.000MHZ-20-D-3-H-T。两颗负载电容 C5/C6 的原生属性均为风华 0603CG300J500NT，30 pF、±5%、C0G。用器件和实际网络确认 OSC_IN、OSC_OUT 及两个地端。Y1 的订货后缀 20 指定负载 20 pF，不能直接套系列标准的 18 pF。

按 [ST AN2867 Rev 25](https://www.st.com/resource/en/application_note/cd00221665-oscillator-design-guide-for-stm8afals-stm32-mcus-and-mpus-stmicroelectronics.pdf) 第 12–14 页和 [DS5319 Rev 18](https://atta.szlcsc.com/upload/public/pdf/source/20220812/8363ACEC51AD55ECEB84799464F7CB85.pdf) 第 52 页表 22、第 53 页图 24，等效总寄生 Cs 要包含 MCU 引脚与板上寄生。两只等值电容时，CL = C/2 + Cs。5 pF 是一个假设，ST 提到的 10 pF 也仅是粗估。

| 每颗外接电容 | 假设 Cs | 等效负载 | 仅计电容 ±5% |
| ---: | ---: | ---: | ---: |
| 30 pF（在板） | 5 pF | 20 pF | 19.25–20.75 pF |
| 30 pF（在板） | 10 pF | 25 pF | 24.25–25.75 pF |
| 20 pF（候选） | 10 pF | 20 pF | 19.50–20.50 pF |

当前 30 pF 高于 ST 常见 5–25 pF 范围。按 [Abracon 450669 Rev AD](https://abracon.com/Resonators/ABLS.pdf) 第 1 页表 1 和第 2 页订货码，8 MHz 基频档取 ESR 上限 80 Ω、C0 上限 7 pF。按 ST 的最小启动跨导 25 mS 和标称 CL 20 pF 计算。

- gmcrit = 4 × ESR × (2πf)² × (C0 + CL)² ≈ 0.5894 mS。
- gm / gmcrit ≈ 42.4，大于 AN2867 §3.4 的 5。公式假定外接电容等值且晶体看到标称负载。网页切换寄生时，标称匹配筛查的数值保持不变。
- 尚需估计寄生并通过样机频偏、温压边界冷启动、驱动功率和串阻试验确认。按 AN2867 第 18–19 页，负阻法安全系数 Sf = (RADD + ESR) / ESR，HSE 目标 ≥5。实测负阻系数和上述跨导比是两项不同证据。晶体允许最大驱动功率为 1000 µW。没有晶体实测电流，不能用 MCU 表内的驱动电流直接替代。

## 2　U2 的压差和热预算

[永裕泰 AMS1117 Series](https://atta.szlcsc.com/upload/public/pdf/source/20210901/A75ADDE6A17DEE0002F2A58A8D1F3634.pdf) 第 1–4 页对应 C2891839，SOT-223。手册第 1 页给出输入和输出各 10 µF 的典型电路。第 2 页推荐结温上限 125 °C。第 3 页在 100、500、1000 mA 的最大压差分别为 1.20、1.25、1.30 V。第 4 页给出无散热片热阻 120 °C/W。没有将过温保护点当作可持续工作温度。

按 U2.3 脚输入 5 V、25 °C 环境、输出低限 3.235 V、静态电流上限 10 mA 估计损耗 P = (Vin − Vout) × Iout + Vin × Iq，Tj ≈ Ta + P × θ。压差余量另用输出高限 3.365 V。

| 假设负载 | 压差余量 | 功耗估算 | 结温估算 |
| ---: | ---: | ---: | ---: |
| 100 mA | 435 mV | 0.2265 W | 52.18 °C |
| 500 mA | 385 mV | 0.9325 W | 136.90 °C |
| 1000 mA | 335 mV | 1.815 W | 242.80 °C |

超温区是线性外推警示，实际器件可能更早进入热保护。板上铜面积、气流、同时负载、输入线损和最坏环境均待核。压差充足时依然可能过热。没有据此给整板标定额定电流。

C8/C9 的原生属性为 Samsung CL10A106KP8NNNC，0603、10 µF、±10%、10 V、X5R。此次可取得的[供应商所列系列资料](https://item.szlcsc.com/datasheet/CL10A106KP8NNNC/20411.html)未提供可确认到本料号的直流偏压曲线，稳压器手册也未明确陶瓷电容稳定性所需的有效容量、ESR 窗口。需补充 C8 在 5 V、C9 在 3.3 V 的偏压、温度与老化数据，核对稳定性边界并做负载阶跃试验。保留器件原值。

## 3　从 PCB 到供电压降

读取 PCB1 的铜层厚度、介质及每一段实际线宽。按焊盘边界、跨层孔与分支切分，焊盘等电位。路径长度仅计焊盘外的水平走线，孔壁电阻单算。上游取 J1.1 或 U2.4。未将 U2 的两个输出焊盘当作两路独立电源。电源面、并联环路、圆弧和断路不使用这套树形路径算法。

- 工程顶底铜厚为 35.0266 / 35.0012 µm。孔跨距按铜层中心距离约 1.545 mm。假定 20 °C、铜电导率 58 MS/m、成品孔径 12 mil、孔壁铜 20 µm。板厂实物公差未确认。
- 直线电阻按 ρL/(wt) 估算，过孔按 ρL/[πt(d+t)] 估算。忽略焊盘扩散电阻、泪滴的额外截面、接触电阻与温升。多负载时先累加共用线段电流。当前模型未求解地平面与回流电压，也未计算瞬态 PDN 阻抗。

| 路径 | 水平线长 | 过孔 | 正向电阻 |
| --- | ---: | ---: | ---: |
| J1.1 → U2.3 | 8.37 mm | 0 | 8.11 mΩ |
| U2.4 → U1.9 VDDA | 45.47 mm | 2 | 54.09 mΩ |
| U2.4 → U1.36 VDD_2 | 9.92 mm | 0 | 18.60 mΩ |
| U2.4 → U3.16 VCC | 37.31 mm | 2 | 38.79 mΩ |

示例中 U1.9 单独承受 10 mA 时估算正向压降约 0.541 mV。另给 U3.16 加 20 mA，共用铜段电流增加，U1.9 估算变为 1.143 mV。应结合实际最大并发负载和允许噪声预算判断下一版是否调整 VDDA 支路。

## 复验

在完整仓库或跨板评审包根目录安装 Pillow、Shapely 2.x 后执行。默认只读，`--check` 验证归档与页面数据。附加 `--loads` 的示例使用 Python 传递 JSON，兼容 PowerShell。生产检查当前应返回 2。

~~~sh
python tools/b_electrical.py --check
python -c "import subprocess,sys,json; subprocess.check_call([sys.executable,'tools/b_electrical.py','--check','--loads',json.dumps({'U1.9':10,'U3.16':20})])"
python tests/test_b_electrical.py
python tools/b_electrical.py --require-ready
~~~

已安装嘉立创 EDA 专业版 CLI 时，可用 `python tools/live_transfer.py --b-r2 --out ../B-live.json` 在独立的临时副本重查。输出须为新文件。重新生成派生数据使用 `python tools/b_electrical.py --write`，不会自行采集新 DRC 或批准生产。
