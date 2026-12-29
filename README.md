<div align="center">

# BoardCraft 板匠

**让嘉立创 EDA 的工程检查有据可查**

[▶ 3 分 44 秒软件介绍主片](assets/boardcraft-software-intro.mp4) · [42 秒体验故障实验室](assets/pulse-lab.mp4) · [56 秒看封装修订](assets/pulse-r2.mp4) · [评审指南](docs/评审指南.md) · [案例与动图](repro_codex/README.md) · [English](README_EN.md)

`boardcraft-contest v1.0.0`　·　AI Agent 赛道　·　#嘉立创EDA AI生态热身赛

[![BoardCraft offline evidence](https://github.com/mengqy2022/BoardCraft/actions/workflows/contest-review.yml/badge.svg)](https://github.com/mengqy2022/BoardCraft/actions/workflows/contest-review.yml)

</div>

## 复现说明（评委快速路径）

**安装步骤**（Python 3.10+；离线复现无需打开 EDA，也无需嘉立创账号）：

```sh
git clone https://github.com/mengqy2022/BoardCraft.git
cd BoardCraft
python -m pip install Pillow "shapely>=2,<3" scipy
```

实机复查另需嘉立创 EDA 专业版原生 `lceda-pro` CLI（示例记录版本 4.1.128）；视频重制另需 `websockets>=15`、`edge-tts`、Chrome/Chromium 与 FFmpeg。

统一入口是 `tools/boardcraft.py`：`check` 做离线规则映射检查，`live` 串行编排实机规则、质量、电气、打包与故障实验室。全部工具按用途分层索引见 [tools/README.md](tools/README.md)。

**至少 3 个可运行测试案例**（在仓库根目录依次运行，预期输出已实测核对）：

| # | 案例 | 运行命令 | 预期结果 |
|---|---|---|---|
| 1 | 规则自动路由 | `python tests/test_route_rules.py` | `Ran 10 tests ... OK`，退出码 0 |
| 2 | PCB 阶段门槛校验 | `python tests/test_pcb_stage.py` | `Ran 1 test ... OK`，退出码 0；缺证据时正确判失败 |
| 3 | 原理图 DRC 实证核对 | `python tests/test_schematic_drc_evidence.py` | `Ran 4 tests ... OK`，退出码 0；从 `SCHEMATIC_REVIEW.md` 解析出 0 error / 0 短路 / 11 warn，且 15 个关键网名齐全 |

**全量复验**（其余 11 个案例见下方「离线测试」表）：

```sh
python tools/boardcraft.py check --coverage          # 86 条规则映射 + 9 条机械规则
python -m unittest discover -s tests -p "test_*.py"  # 293 项离线单测，OK
python tools/judge_demo.py                            # 六套原生工程复放，退出码 0
```

需嘉立创 EDA 专业版 CLI 时：`python tools/boardcraft.py live --project <工程.eprj3> --out ../live-out --evaluate`（`--out` 须是工程目录外的新目录）。`production_release` 恒为 `false`。CI（`.github/workflows/contest-review.yml`）每次推送自动复跑 14 条主检查与独立评审包。

## 两块板都没有飞线，怎样判断布局和布线？

[打开质量评估页](review/quality.html) · [29 项判据与计算方法](docs/PCB质量评估.md) · [完整数据](evidence/quality.json) · [本次专业版复查](evidence/quality-cli.json)

从「线宽实验」选择 8 mil。A 的原生 DRC 显示 0 错误，B 触发 5 个错误，项目的 10 mil 电源下限在两块板上都触发否决。再切换「总览」，选中 3V3 可查看真实电源走线，点选任一维度查看依据。涉及不同封装、网表或证据范围时只展示设计差异。

[![八维评估、三次网格估算和真实线宽实验](review/quality.gif)](review/quality.html)

解压后打开 HTML 即可使用。执行 `python tools/quality.py --check` 离线复算。检查自己的工程可使用 `python tools/quality.py 工程.eprj3 --live --out ../新评审`。

## 直接打开实际工程

完整解压后打开 [原生工程导航](review/projects.html)，复制工程路径，在嘉立创 EDA 专业版中打开本地 `.eprj3`。请保留相邻的 `sch` 和 `pcb` 文件夹。推荐从 [Pulse R2](examples/F_Pulse_R2/README.md) 开始。另有 [R1](examples/F_Pulse/README.md)、[A 按键指示灯](examples/A_Button_LED/repro_codex/README.md)、[原 B](examples/B_STM32_MinSys/repro_codex/README.md) 和 [B R2 最小系统](examples/B_STM32_R2/README.md)。

五份解压工程均已在专业版 4.1.128 中核对 P1 和 PCB1。PCB 均为 0 错误、0 飞线。A 有 1 条原理图警告，B 两版各有 4 条。本软件只提供设计侧检查，不含投板前实物测试或制造放行。[打包、打开与复验说明](docs/跨板验证.md)

## 同样通过 DRC，供电回路有什么区别？

[打开五份工程的电气评审](review/electrical-suite.html) · [检查你自己的工程](docs/跨工程电气评审.md) · [原生 CLI 记录](evidence/electrical-suite-cli.json)

在「逐脚去耦」中从 B Codex 切换到 B R2。原 B 的 VBAT 和 VDD_3 都指向 C1，B R2 的 VBAT 有独立的 C10。再看「供电与回地」，两版的 U1.36 回流估算均对网格敏感。[查看 J2 两脚间的剖面](review/b-return-neck.png)，底层填充区约 0.94 mil，计入 Gerber 描边后约 8.94 mil。

[![在 B、B R2 与 Pulse R2 之间切换，查看去耦、晶振、稳压器和回流](review/electrical-suite.gif)](review/electrical-suite.html)

解压后可直接打开 HTML。要检查其他单板单页工程，安装下方依赖后执行 `python tools/electrical.py 你的工程.eprj3 --out ../新报告`。加 `--live` 可在专业版临时副本中复查支持的目录结构。配合 `--plane` 使用重铺后导出的底层 Gerber 估算地铜两端电阻。

## B R2 · 标称 1 A，为什么先看 500 mA？

[打开电气评审](review/b-electrical.html) · [计算过程与原厂依据](examples/B_STM32_R2/ELECTRICAL.md) · [逐段数据](examples/B_STM32_R2/evidence/electrical.json)

选择 5 V、500 mA、25 °C，按永裕泰手册的无散热片热阻估算，压差余量还有 385 mV，结温却可能达到 137 °C，超过 125 °C 推荐上限。切换到 100 mA 看风险如何变化。负载和散热条件都是示例，样机未测。

切到「晶振负载」，改变假设寄生，观察板上两颗 30 pF 电容的负载偏差。在「供电铜路」点选 U1.9，可追踪 PCB1 上的两处换层。解压后用浏览器打开页面。运行 `python tools/b_electrical.py --check` 可离线复核。

[![B R2 温升、晶振及供电路径的六个交互工况](review/b-electrical.gif)](review/b-electrical.html)

## B R2 · 零飞线后，供电还有绕行吗？

[拖动对照原 B、试布与 R2](review/b-revision.html) · [原理图动图](examples/B_STM32_R2/B_SCH.gif) · [原生工程与资料依据](examples/B_STM32_R2/README.md) · [检查记录](examples/B_STM32_R2/evidence/comparison.json)

试布和 R2 的 PCB DRC 都为零。沿 U2 的 3V3 铜路检查，试布有 4 处指定电容焊盘可被绕过，修订后 8 处全部通过。两条晶振线下方的地铜投影缺口均降至 0 mm。代价是相对原 B 新增 4 只电容、5 个过孔，3V3 含分支总线长增加约 40 mm。晶振起振裕量与供电性能仍需验证。

[![原 B、试布与 R2 的真实阶段截图](examples/B_STM32_R2/B_PCB.gif)](review/b-revision.html)

离线复算用 `python tools/b_revision.py --check`。已安装嘉立创专业版 CLI 时，执行 `python tools/handoff.py ../Boards.zip` 可打包五份工程，逐份重开复查，并在 ZIP 旁生成同名 JSON。请使用新文件名。

## 同为 8 mil，为什么只有 B 板报错？

[跨板实验](review/transfer.html) 回放两份临时副本的 20 → 10 → 8 → 20 mil 线宽试验。A 的默认下限是 5 mil，B 的下限是 10 mil。B 的 5 个错误逐条对应修改过的 5V 导线。电源专项要求在两块板都能拦下 8 mil。切换「B 板去耦」检查四条 MCU 支路和未确认的回路。

[![对照两份临时工程的实际 DRC 记录](review/transfer.png)](review/transfer.html)

## 如果原理图和 PCB 同时把地脚接错了呢？

在 [Pulse 故障实验室](review/lab.html) 中点「注入故障」，让 STM32 的 VSS_3 同时出现在两张图的 3V3 网络。两张图仍然一致，独立的引脚要求会指出 U2.47 应接 GND。再点「恢复原值」查看同一项检查如何恢复通过。

[![点击观看六个故障的操作演示](review/lab.png)](assets/pulse-lab.mp4)

完整解压后双击 `review/lab.html`，可尝试电源错网、去耦移位、同网焊盘相碰、USB 封装回退、移除局部地孔和电源降宽。浏览器用本地数据计算选定判据，并与 Python 复算结果对照。支持导出本轮 JSON 记录。原生工程不会被修改。

[六种判据及验证边界](docs/故障实验室.md) · [离线复算程序](tools/pulse_lab.py) · [下一阶段优先级](docs/ROADMAP.md)

## 同一块板，两版 DRC 都为零，为什么还要改？

**Pulse R2** 是原创案例 F 的第二版。两层板，55.88 × 45.72 mm，USB-C 供电。STM32F103 读取热敏电阻，双键调节阈值，RGB 和串口反馈温度状态。两版的 36 个器件位置和 140 个逻辑脚连接一致。用厂家图纸复核时发现，R1 的 USB-C 端子焊盘长 1.20 mm，推荐值为 1.60 mm。R2 改了封装和局部铜线，保留初版供对照。

[原生工程与使用说明](examples/F_Pulse_R2/README.md) · [采购清单](examples/F_Pulse_R2/purchase.csv) · [逐焊盘数据](examples/F_Pulse_R2/evidence/patterns.json) · [工程门禁](examples/F_Pulse_R2/evidence/project-gate.json) · [CLI 复查](examples/F_Pulse_R2/evidence/live-cli.json)

[![播放 56 秒视频，查看 USB1 同比例焊盘和槽孔对照](review/revisions.png)](assets/pulse-r2.mp4)

完整解压后双击 [review/index.html](review/index.html)，默认显示 R2。GitHub 文件预览仅显示源码。离线页面可以这样体验。

| 操作 | 可以检查什么 |
| --- | --- |
| **对比 ↔** → USB1、LED1、SW1、SW2 | 切换白色推荐轮廓。R2 的 24 个目标焊盘均与图纸标称几何相符，另 32 个器件还没有图纸配置。 |
| **去耦** → C7 → U2.48 | 追踪供电线、两端地焊盘及分别连接到底面地铜的过孔。 |
| **体验** → 模拟 RT1 开路 | ADC 变为 4095，红蓝同亮。串口 FAULT 来自计算预览。 |

**两版均通过 10 组设计检查。** 原理图和 PCB 的 CLI 复查均为零错误、零警告，飞线为零，24 个目标焊盘与标称图纸一致。接口插合、亮度与钢网等实物项目不在本软件检查范围内。

```sh
python -m pip install Pillow "shapely>=2,<3" scipy
python tools/project_gate.py examples/F_Pulse_R2 --recompute
python tools/pulse_preflight.py --r2 --check
python tools/build_review.py --check
python tools/pulse_lab.py --check
```

这四项检查可离线执行。已安装嘉立创专业版 CLI 时，运行 `python tools/live_pulse.py --r2` 在临时副本重查。使用[封装图纸核对工具](docs/封装图纸核对.md)可为其他 PCB 配置型号和焊盘数据。

### F · Pulse R2 分步回放

[原理图 11 帧](examples/F_Pulse_R2/F_SCH.gif) · [PCB 12 帧](examples/F_Pulse_R2/F_PCB.gif) · [R1 基线](examples/F_Pulse/README.md) · [R1 演示 51 秒](assets/pulse-review.mp4)

![Pulse R2 原理图和 PCB 原生图元分步回放](examples/F_Pulse_R2/F_ALL.gif)

## 用 D 案例检查错网

**当原理图和 PCB 把同一个地脚接到正电源，DRC 还会报错吗？** D 例有 228 个有网引脚，逐脚比对完全一致，保存的 PCB DRC 为零。BoardCraft 读取 STM32 符号脚名和网络分类，发现 U6.7 的 VSS/VSSA 接到了 +3V3。修正版单独保留，方便用同一检查器验证两种结果。

> **使用范围**　本软件用于绘图、规则检查与设计侧证据复核，不含投板前实物测试、板厂原件或样件实测；工程审查未关闭的副本不得直接用于制造。

## 功能演示 · 软件介绍主片（3 分 44 秒）

[▶ 播放软件介绍主片](assets/boardcraft-software-intro.mp4) · [在线直链](https://raw.githubusercontent.com/mengqy2022/BoardCraft/main/assets/boardcraft-software-intro.mp4) · [视频说明与时间轴](视频说明.md) · [复现录制脚本](scripts/render_software_intro.py)

1600 × 900，H.264 + AAC 中文配音与烧录中文字幕，12 fps，2685 帧，223.91 秒，4,980,432 B，SHA-256 `0a52162ba1be228d3999658589f2774e6df22518f618c9c70b3d193772c568c7`。画面由真实 D 例错网开屏动画、真实浏览器交互截帧、真实 CLI 终端输出与实测数据卡合成，不是静态图片轮播；随公开仓库提供，评审期间可直接查看。发布简介完整保留参赛话题 `#嘉立创EDA AI生态热身赛`。

| 官方演示要求 | 时间轴与可核验内容 |
| --- | --- |
| 开篇动画（引出品牌） | 00–21 秒：真实 D 例「DRC 0 error / 飞线 0 仍有 U6.7 错接 +3V3」→ 86 条规则映射 / 9 条机械判据扫描锁定 → 绿色检查锚点收束为「BoardCraft 板匠」与话题；三拍均来自产品真实机制 |
| 使用场景（目标用户 / 场景 / 问题） | 21–39 秒：面向用 AI 辅助画原理图和 PCB 的硬件开发者，解决「画得出来却不知道对不对」；Pulse R2 温度板，36 器件 / 22 网络 / 10 组检查 |
| 操作演示（真实输入 / 过程 / 可核验结果） | 39–90 秒：实跑 `boardcraft.py check --coverage`、`judge_demo.py`、`pulse_lab.py --check`，R1/R2 修订切换与逐脚去耦追踪；170–205 秒：一键部署 `git clone` + `pip install`、三条最小案例实测预期与 `live --help` |
| 条件变化与异常处理 | 90–109 秒：注入电源错网定位 U2.47 应接 GND，再恢复原值，原工程不变；109–124 秒：缺输入执行 `boardcraft.py check --rules PCB-V08` 返回 `blocked=1` / `HOLD`，不冒充通过 |
| 完成情况与现有限制 | 124–170 秒：293 项单测、14 条 CI、五例真实几何对照（工程成品按金标准规则可判 B/C/E Codex 胜，铜线段数不作评分，模型能力不排名）；仅绘图与静态设计检查，不含实物测试与制造放行 |
| 复现方法 | 见上方「复现说明」三条命令；视频本身可用 `python scripts/render_software_intro.py` 复现 |

历史素材归档：[55 秒错网检测视频](assets/boardcraft-contest.mp4) · [15.5 秒循环动图](demo.gif) · [105 秒早期中文配音版](demo.mp4) · [视频脚本](视频脚本.md)

## 先试一次

[下载仓库 ZIP](https://github.com/mengqy2022/BoardCraft/archive/refs/heads/main.zip) 并完整解压，在仓库根目录使用 Python 3.10+ 执行以下命令。无需打开 EDA。

```sh
python -m pip install Pillow
python tools/judge_demo.py
```

命令重新读取 6 套原生工程、已归档的 CLI 结果和 18 个 GIF，核对已知反例与修正。退出码 0 代表演示成功检出预期结果。工程审查仍然阻断，直接运行 `python tools/contest_audit.py examples` 会返回 1。详情见[原始复核报告](evidence/contest-audit/README.md)。

## 历史对照组 · 五个案例，六套快照

| 工程与源文件 | 本例展示的能力 | 观察到的限制 |
| --- | --- | --- |
| [A · 5 V 按键 LED](examples/A_Button_LED/repro_codex/README.md) | 供电、极性、限流、接地 | J1 供应商属性待核 |
| [B · STM32F103](examples/B_STM32_MinSys/repro_codex/README.md) | 功能分区、19 个元件的布局和走线 | 晶体 Y1.2 标注和 USB 单脚预留待核 |
| [C · GD32E230](examples/C_GD32_4Layer/repro_codex/README.md) | 回到双层板，与历史四层实验对照 | 保留大量原板几何，3 个单脚网络 |
| [D · 0–20 mA](examples/D_0_20mA/repro_codex/README.md) 和 [接地修正版](examples/D_0_20mA/repro_codex/U6_GND/README.md) | 电源脚错网检查与正反例 | 原样严禁上电，修正版未实测 |
| [E · STM32G474](examples/E_STM32G474RET6/repro_codex/README.md) | 核验 7 个电源网络和两组 USB 端点 | 练习题复现，电源能力与高速性能待核 |

### B 例分步回放

![B 例原理图及 PCB 分步回放](examples/B_STM32_MinSys/repro_codex/B_ALL.gif)

<details>
<summary>A · LED</summary>

[查看工程和证据](examples/A_Button_LED/repro_codex/README.md)

![A · LED](examples/A_Button_LED/repro_codex/A_ALL.gif)

</details>

<details>
<summary>C · GD32E230</summary>

[查看工程和证据](examples/C_GD32_4Layer/repro_codex/README.md)

![C · GD32E230](examples/C_GD32_4Layer/repro_codex/C_ALL.gif)

</details>

<details>
<summary>D · 0–20 mA · 禁止上电 / Do not power</summary>

[查看工程和证据](examples/D_0_20mA/repro_codex/README.md)

![D · 0–20 mA · 禁止上电 / Do not power](examples/D_0_20mA/repro_codex/D_ALL.gif)

</details>

<details>
<summary>D · U6 GND</summary>

[查看工程和证据](examples/D_0_20mA/repro_codex/U6_GND/README.md)

![D · U6 GND](examples/D_0_20mA/repro_codex/U6_GND/D_ALL.gif)

</details>

<details>
<summary>E · STM32G474</summary>

[查看工程和证据](examples/E_STM32G474RET6/repro_codex/README.md)

![E · STM32G474](examples/E_STM32G474RET6/repro_codex/E_ALL.gif)

</details>

## 与历史版本的关系

- 参赛项目于 2026-12-11 立项。创建记录见 [GitHub](https://api.github.com/repos/mengqy2022/BoardCraft)，开发过程见[原始提交](https://github.com/mengqy2022/BoardCraft/commits/main/)（截至 2026-12-29 累计 95 次连续提交，自立项日起按阶段持续落盘，非临近截止一次性上传）与[时间线](赛事开发时间线.md)。
- 参赛版独立运行。早期 boardcraft v3.0.2 的规则与测试、12 月 8 日和 10 日的素材及本次新增贡献均在 [provenance.json](provenance.json) 单列。继承内容保留原始日期。
- [历史案例和提示词](examples/README.md)保留 WorkBuddy 版本。[复现对照](repro_codex/README.md)记录各版原始数据。C 沿用原板几何，D 保留大量铜段，E 不同版本网络拓扑有差异，不作模型效率排名。
- [来源及许可](docs/SOURCES.md)列明原版电路、练习资料及自有开发范围。D、E 的上游再分发许可未独立核实。赛事资格与报名状态由主办方确认。
- [赛事交付包](赛事交付包/README.md)（发布文案与简介、封面、跨模型结论详版、规则 02-1 脱敏说明） · [开发线证据](开发线证据/README.md)（64 个可复现验证目录） · [下一阶段建议](docs/ROADMAP.md) · [历史立项声明](参赛标的与合规声明.md) · [阶段验收表](目标验收表.md) · [开发记录](CHANGELOG.md)

## 安装与运行

### 独立安装

把本仓库根目录作为 `boardcraft-contest` 安装到 `~/.codex/skills/boardcraft-contest` 或 `~/.workbuddy/skills/boardcraft-contest`。目录内应直接包含 [SKILL.md](SKILL.md) 和 [provenance.json](provenance.json)。保留已有的全局 `boardcraft` 目录。

绘图与实时 DRC 使用嘉立创EDA 专业版原生 `lceda-pro` CLI。示例记录使用 4.1.128。离线检查使用 Python 3.10+，无需打开 EDA。GIF 解码需 Pillow。

### 从原理图到成品复核

1. 读取项目快照，按[路由说明](references/task-routing-lite.md)生成清单。规则、网络或修订变化都会使旧清单失效。
2. 导入前用 `python tools/contest_audit.py pins netlist.json inventory.json` 核对供电脚、接口和单脚网络。需要指定电源域或接口极性时加载[项目约束](tools/README.md)。
3. 保留独立布局与成品快照。使用 `python tools/contest_audit.py review <案例目录> --gif` 核对重开、网表、网络类和动图。无动图任务省略 `--gif`。

[六套工程的离线结果](evidence/contest-audit/README.md)单独列出规则检查、历史 DRC、阶段阻断和已知错网。不能据此放行生产。

## 离线测试

在仓库根目录运行以下命令。完整测试共 293 项，几何与地铜复算使用 Shapely 2.x 和 SciPy；`tools/boardcraft.py check --coverage` 校验规则映射（86 条规则、9 条机械规则）。

```bash
python -m pip install Pillow "shapely>=2,<3" scipy
python -m unittest discover -s tests -p "test_*.py"
```

| # | 案例 | 运行命令 | 预期结果 |
|---|---|---|---|
| 1 | 规则自动路由 | `python tests/test_route_rules.py` | 10 个用例全部 OK，退出码 0 |
| 2 | PCB 阶段门槛校验 | `python tests/test_pcb_stage.py` | 1 个用例 OK，退出码 0；缺证据时正确判失败 |
| 3 | 原理图 DRC 实证核对 | `python tests/test_schematic_drc_evidence.py` | 从 `SCHEMATIC_REVIEW.md` 解析 DRC 记录：0 error / 0 短路 / 11 warn，且 15 个关键网名齐全 |
| 4 | 绘制能力工具自测 | `python tests/test_design_capabilities.py` | 19 项，含装配间隙、引脚映射、端点、阶段证据和过程帧 |
| 5 | 参赛版回归 | `python tests/test_contest_audit.py` | 17 项，含错网反例、规则内容过期、成品复核与 GIF |
| 6 | Pulse 工程门禁 | `python tests/test_project_gate.py` | 11 项，含物料、证据时效与 CLI 清理 |
| 7 | Pulse R2 修订检查 | `python tests/test_pulse_r2.py` | 10 项，含孔槽、脚号、采购与跨版本证据 |
| 8 | 故障实验室 | `python tests/test_pulse_lab.py` | 8 项，含恢复、边界、错误原因、过期证据和原文件保护 |
| 9 | 跨板核对 | `python tests/test_transfer.py` | 12 项，含线宽、铜路和解压核验 |
| 10 | B R2 修订与交付 | `python tests/test_b_revision.py` | 12 项，含供电旁路、晶体参考铜、BOM、动图和失败保护 |
| 11 | B R2 电气估算 | `python tests/test_b_electrical.py` | 15 项，含晶振增益、稳压器、铜阻、共享支路和生产阻断 |
| 12 | 跨工程电气评审 | `python tests/test_electrical.py` | 25 项，含位号与网络改名、器件匹配、地铜开槽、证据绑定和报告保护 |
| 13 | PCB 质量评估 | `python tests/test_quality.py` | 25 项，含缺证、否决、几何反例、网格平移与可比性 |
| 14 | F1–F5 与历史回放（新增 10 组） | `python -m unittest discover -s tests -p "test_*.py"` | 全量 293 tests OK；其中新增 124 项：F1 会话驱动 16 / CLI 7、F2 通用门禁 7、F3 器件发现 9、F4 规则映射 14、F5 live 编排 13、V09 审查 3、P0.3 门禁 43、蓝色布线 12 |

案例 1～3 官方复现最小集（见「复现说明」），1、2 沿用上游测试且参赛版扩展了路由实现；案例 3～14 为本项目新增，合计 293 项。单元测试通过表示工具按预期检出问题，工程是否可用须另审。

## 实战与开发资料

[Skill 入口](SKILL.md) · [规则清单](profiles/catalog.json) · [引脚与网络类约束](profiles/contest-examples.json) · [工具说明](tools/README.md) · [复核证据](evidence/contest-audit/results.json)

早期 STM32F103 实战保留了 [纯 CLI 画布](evidence/schematic_cli_raw.png)、[规则版画布](evidence/schematic_canvas.png)和 [DRC 审查记录](evidence/SCHEMATIC_REVIEW.md)。当时报告为 0 错误、11 条警告。新旧版本分别记录。

## 许可与目录级边界

本仓库混合自有内容与第三方内容，GitHub 自动许可识别可能显示 `NOASSERTION`；以以下目录级声明与[来源清单](docs/SOURCES.md)为准。

| 范围 | 许可 / 条款 |
| --- | --- |
| 仓库自有文档、规则与辅助代码 | [CC BY-SA 4.0](LICENSE.txt) |
| `examples/C_GD32_4Layer/repro_codex/BoardCraft_C_Codex/`（沿用上游几何的双层对照副本） | 上游 [GPL 3.0](LICENSES/GPL-3.0.txt)，仅该目录按上游条件提供；C 例其余自有说明仍按 CC BY-SA 4.0 |
| 嘉立创 EDA 库对象、器件封装、厂商规格与外部工具 | 各自权利人条款；随复现工程附带不构成重新授权 |
| 例子 D/E 原题包、原考试工程、供应商 PDF、用户附件 | 不随公开仓分发，未取得独立再分发授权文本 |
| `examples/F_Pulse/Pulse_R1_Review.zip`、`examples/F_Pulse_R2/Pulse_R2_Review.zip` | 历史评审包，仅作设计记录归档，非软件交付条件或制造放行依据 |

本软件仅提供 PCB 绘图与静态设计检查，不承载成品资料、板厂书面原件、钢网或样件实测门禁。
