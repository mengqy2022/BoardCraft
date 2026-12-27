# F　Pulse R1 温度交互板

**双层 · 55.88 × 45.72 mm · STM32F103C8T6 · USB-C 仅取电**

**当前状态为评审样例，暂不投板。** [51 秒演示](../../assets/pulse-review.mp4) · [投板前的四组复核](PREFLIGHT.md) · [独立 CLI 复查](evidence/live-cli.json)

点 **投板前** 可定位器件，按白色虚线对照推荐焊盘。点 **去耦** 可查看 7 个支路的实际供电线段和地孔。**体验** 支持 RT1 开路、短路和串口文本预览。

[打开评审页面](../../review/index.html) · [电路及引脚](DESIGN.md) · [物料](bom.json) · [设计审查](REVIEW.md) · [完整门禁](evidence/project-gate.json) · [历史评审包](Pulse_R1_Review.zip)

> **历史评审包口径（2026-12-27，合规核查 C3）**：`Pulse_R1_Review.zip` 含 Gerber/钻孔等成品资料，仅为早期设计审查的历史归档，与 `evidence/stage-final.json`、`evidence/project-gate.json` 的 CAM 记录绑定而保留原字节。它**不是**本软件的交付条件，也**不是**制造放行依据或可复现制造级导出；软件侧只提供绘图与静态设计检查，不含投板前实物测试、板厂书面原件或样件实测。

为独立参赛版设计的第一个原创完整工程。没有 WorkBuddy 基线。双击解压后的 `review/index.html`，选择 **体验**，拖动温度并按 UP 或 DOWN。页面按理想热敏电阻模型计算，未连接实物。选择 **器件** 输入 U2、RT1 或物料号，点击即可查看位置、网络和相邻净距。切换至 **原理图** 或 **PCB 回放** 播放按原生图元分组的 CLI 画布回放。不是实时录像。

## 打开与核验

使用嘉立创 EDA 专业版打开 [BoardCraft_F_Pulse.eprj3](BoardCraft_F_Pulse/BoardCraft_F_Pulse.eprj3)，保留相邻的 sch 和 pcb 目录。建议复制一份再编辑。原生图页和 PCB 由项目文件关联。证据目录的两个独立 PCB 文件用于复核历史，不能替换成品。

在仓库根目录执行以下命令。Python 3.10 以上，重算几何使用 Shapely 2.x。项目验证时使用 2.2.0。

```sh
python -m pip install Pillow "shapely>=2,<3"
python tools/project_gate.py --recompute
python tools/pulse_preflight.py --check
python tools/build_review.py --check
```

10 组检查涵盖规则分类、引脚功能、逐脚网表、重开结果、网络类、动图、规则文档、布局、终检及跨阶段证据。离线命令重算几何和归档一致性。若已安装嘉立创专业版且 `lceda-pro` 在 PATH，另运行 `python tools/live_pulse.py --out my-check.json`。此命令仅接受归档一致的 F，在临时副本对原理图执行完整 DRC，重建 PCB 铜区，执行完整 DRC、查询飞线并复查所有引脚。只会关闭本次会话，结果写入新文件。修改 R1 后需建立新修订的阶段证据。

| 存档 | 结果 |
| --- | --- |
| [布局](evidence/stage-layout.json) | 11 项，40 个装配对象，67 个电源和接地端点，尚未布线 |
| [首检](evidence/first_pass.json) | 泪滴前 PCB DRC 与飞线均为零 |
| [重开](evidence/reopened.json) | 原理图与 PCB 完整 DRC 均为空，飞线为零，200 个线段，48 个过孔，60 个泪滴 |
| [终检](evidence/stage-final.json) | 26 项含不适用说明，未做样机验证 |
| [实际铜路](evidence/copper.json) | 117 个有网物理焊盘，7 个供电与回地支路，13 段 LQFP 局部降宽 |
| [Gerber](evidence/cam.json) | 4 个安装孔、4 条 USB 外壳槽、板框与泪滴记录 |

## 示例固件

[源代码](firmware/pulse.c) 采用复位后的 HSI 8 MHz。无需外部库，使用 Arm GNU Toolchain 的 GCC、binutils 和 Python 生成查表数据及二进制。第二条命令可选，使用宿主机 GCC 检查温度查表边界。命令仅编译和测试。

```sh
python examples/F_Pulse/firmware/build.py build-pulse
python examples/F_Pulse/firmware/build.py build-pulse --host
```

Arm GNU Toolchain 14.2.Rel1 编译得到 828 字节的 pulse.bin，栈顶 0x20005000，复位入口 0x0800008D。宿主机检查覆盖 50 个温度分界两侧、25 °C 标称值、开路与短路。首板到手后先验证供电及极性，再通过 J2 的 SWD 在 0x08000000 下载，调试器只采样 VTref。J3 串口 9600 8N1，默认阈值 25 °C。SW1 上调、SW2 下调，±1 °C 内亮绿灯，偏热红、偏冷蓝，近电源轨的异常读数以红蓝同时亮和 FAULT 显示。显示范围限 0–50 °C，超出范围会限幅，不能用于保护控制。I²C 与串口接收仅预留。

| 理想温度 | RT1 | ADC 近似码 |
| --- | --- | --- |
| 0 °C | 28.22 kΩ | 3024 |
| 25 °C | 10.00 kΩ | 2048 |
| 50 °C | 4.16 kΩ | 1203 |

尚未烧录、通电、标定或验证外设。实测清单见[设计输入](DESIGN.md)。Gerber 仅供检查。

## 真实画布回放

[11 帧原理图](F_SCH.gif) · [12 帧 PCB](F_PCB.gif) · [23 帧合并](F_ALL.gif) · [逐帧清单](gif_frames/manifest.json)

![原理图与 PCB 分步回放](F_ALL.gif)
