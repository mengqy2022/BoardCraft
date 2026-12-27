# Pulse R2　同一电路的封装修订

**55.88 × 45.72 mm · 两层 · 36 个器件 · 22 条网络 · 140 个逻辑脚**

[打开双版本对比](../../review/index.html#compare) · [56 秒演示](../../assets/pulse-r2.mp4) · [原生工程](BoardCraft_F_Pulse_R2/BoardCraft_F_Pulse_R2.eprj3) · [采购 BOM](purchase.csv) · [工程门禁](evidence/project-gate.json) · [CLI 复查](evidence/live-cli.json) · [历史评审包](Pulse_R2_Review.zip)

> **历史评审包口径（2026-12-27，合规核查 C3）**：`Pulse_R2_Review.zip` 含 Gerber/钻孔等成品资料，仅为改版前 CAM 的历史评审归档，与 `evidence/stage-final.json`、`evidence/project-gate.json` 的 CAM 记录绑定而保留原字节。它**不是**本软件的交付条件，也**不是**制造放行依据或可复现制造级导出（钻孔文件仍对应 0.50 mm 槽宽）；软件侧只提供绘图与静态设计检查，不含投板前实物测试、板厂书面原件或样件实测。

> **仅供评审，暂不投板。** 推荐焊盘尺寸已复核，USB 插合、LED 亮度、按键实物覆盖及电容降容仍待核实。见[投板前检查](PREFLIGHT.md)。

STM32F103 通过 PA0 读取 NTC 分压，两个按键调整温度阈值。RGB 和串口反馈温度状态。USB-C 只供电。与 [R1](../F_Pulse/README.md) 共用[示例固件和编译步骤](../F_Pulse/README.md#示例固件)。电路功能与引脚分配相同，未进行实板测试。

## 先看哪里

下载并解压整个包，打开 `review/index.html`。点击「对比 ↔」，切换 USB1、LED1、SW1、SW2。金色与青色分别代表两版原生铜垫，白色虚线表示厂家推荐图。取消「推荐图轮廓」可单独观察实际几何。选择 R1 或 R2 可分别查看对应版本的回放、门禁、电源回路和器件表。网页直接读取打包时生成的证据索引，可离线使用。

| 项目 | R1 | R2 |
| --- | --- | --- |
| USB1 端子垫长度 | 1.20 mm | 1.60 mm |
| USB1 屏蔽槽 | 0.60 × 1.20 mm | 0.50 × 1.20 mm |
| LED1 单垫 | 2.105 × 0.98 mm | 1.30 × 1.20 mm |
| SW1、SW2 行距 | 3.70 mm | 3.75 mm |
| 目标焊盘与图纸标称值有差异 | 24 / 24 | 0 / 24 |
| 泪滴 | 60 | 54 |
| PCB DRC / 飞线 | 0 / 0 | 0 / 0 |

差异按每个焊盘的编号、形状、局部坐标、尺寸和槽孔计算。0.001 mm 为 CAD 复核精度。初版偏离标称值的数量不能直接当作缺陷数量。[图纸核对工具与配置说明](../../docs/封装图纸核对.md)介绍如何增加新型号。当前图纸库仅适用于表中三种型号，另 32 个器件仍未进行此项厂家焊盘比对。

## 复验与使用

1. 保持原生工程目录结构，使用嘉立创专业版打开 `BoardCraft_F_Pulse_R2.eprj3`。USB1、LED1、SW1、SW2 采用带 BC_R2_ 前缀的项目封装，保留器件的原厂型号和采购号。采购号在自定义属性 `LCSC Purchase Code`，一键标准化可能恢复旧焊盘。导出采购资料时用 [purchase.csv](purchase.csv) 逐项核对，勿假定商城自动匹配。
2. 从仓库根目录执行以下命令。Python 3.10+，离线几何复算使用 Shapely 2.x。最后一条命令需要已安装且在 PATH 的嘉立创 CLI，在临时副本重建铜区及检查双 DRC、飞线和网表。
3. 根据[设计输入](DESIGN.md)、[六类工程审查](REVIEW.md)和[投板前事项](PREFLIGHT.md)逐项核查，保留 R1、R2 作为不可覆盖的历史修订。

~~~sh
python -m pip install Pillow "shapely>=2,<3"
python tools/project_gate.py examples/F_Pulse_R2 --recompute
python tools/pulse_preflight.py --r2 --check
python tools/land_patterns.py examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2 --require USB1 LED1 SW1 SW2
python tools/build_review.py --check
python tools/live_pulse.py --r2
~~~

[原理图 11 帧](F_SCH.gif) · [PCB 12 帧](F_PCB.gif) · [23 帧合并回放](F_ALL.gif) · [画布记录](gif_frames/manifest.json)

![Pulse R2 原生图元分步回放](F_ALL.gif)
