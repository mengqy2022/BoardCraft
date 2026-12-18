<div align="center">

# BoardCraft 板匠

**让嘉立创 EDA 的工程检查有据可查**

[51 秒体验 Pulse](assets/pulse-review.mp4) · [55 秒看错网检测](assets/boardcraft-contest.mp4) · [评审指南](docs/评审指南.md) · [案例与动图](repro_codex/README.md) · [English](README_EN.md)

`boardcraft-contest v1.0.0`　·　AI Agent 赛道　·　#嘉立创EDA AI生态热身赛

</div>

## 从原创案例 F 开始

**Pulse R1** 是一块 55.88 × 45.72 mm 的双层温度交互板。USB-C 供电，STM32F103 读取热敏电阻，双键调节阈值，RGB 与串口反馈。原理图、PCB、示例固件和工程审查资料可在本仓库复核。

[案例说明](examples/F_Pulse/README.md) · [评审页文件](review/index.html) · [原理图回放](examples/F_Pulse/F_SCH.gif) · [PCB 回放](examples/F_Pulse/F_PCB.gif) · [工程检查报告](examples/F_Pulse/evidence/project-gate.json)

[![点击观看 Pulse 评审演示](review/preview.png)](assets/pulse-review.mp4)

下载并完整解压仓库，双击 `review/index.html`。页面包含 F 和六套历史工程，GitHub 文件预览仅显示 HTML 源码。

| 在 F 中尝试 | 能直接检查什么 |
| --- | --- |
| **投板前** → USB1 | 白色虚线叠加厂家推荐图。实际焊盘长 1.20 mm，图纸推荐 1.60 mm。 |
| **去耦** → C7 → U2.48 | 追踪供电线、两端地焊盘及分别连接到底面地铜的过孔。 |
| **体验** → 模拟 RT1 开路 | ADC 变为 4095，红蓝同亮，查看串口 FAULT 的计算预览。 |

```sh
python -m pip install Pillow "shapely>=2,<3"
python tools/project_gate.py --recompute
python tools/pulse_preflight.py --check
python tools/build_review.py --check
```

**设计检查 10 组通过，投板前仍有 4 组待核。** [嘉立创 CLI 副本复查](examples/F_Pulse/evidence/live-cli.json)的两份完整 DRC 均为空，飞线为零，140 个逻辑脚与归档一致。仍需确认 [USB-C、RGB、按键与稳压电容](examples/F_Pulse/PREFLIGHT.md)。固件已编译，样机未测，制造文件仅供评审。上面三条检查命令可离线运行。如已安装嘉立创专业版 CLI，另用 `python tools/live_pulse.py` 在临时副本重查。

## 用 D 案例检查错网

**当原理图和 PCB 把同一个地脚接到正电源，DRC 还会报错吗？** D 例有 228 个有网引脚，逐脚比对完全一致，保存的 PCB DRC 为零。BoardCraft 读取 STM32 符号脚名和网络分类，发现 U6.7 的 VSS/VSSA 接到了 +3V3。修正版单独保留，方便用同一检查器验证两种结果。

> **安全提示**　禁止给原样 D 投板或上电。六套副本均有工程审查未关闭项。当前公开版本用于学习和核验，尚未放行生产。

## 先试一次

[下载仓库 ZIP](https://github.com/mengqy2022/BoardCraft/archive/refs/heads/main.zip) 并完整解压，在仓库根目录使用 Python 3.10+ 执行以下命令。无需打开 EDA。

```sh
python -m pip install Pillow
python tools/judge_demo.py
```

命令重新读取 6 套原生工程、已归档的 CLI 结果和 18 个 GIF，核对已知反例与修正。退出码 0 代表演示成功检出预期结果。工程审查仍然阻断，直接运行 `python tools/contest_audit.py examples` 会返回 1。详情见[原始复核报告](evidence/contest-audit/README.md)。

[![播放 BoardCraft 参赛视频，B 例原理图与 PCB 回放](assets/contest-cover.jpg)](https://raw.githubusercontent.com/mengqy2022/BoardCraft/main/assets/boardcraft-contest.mp4)

[视频文件](assets/boardcraft-contest.mp4) · [视频来源与时间轴](视频说明.md) · [早期中文配音版](demo.mp4)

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

- 参赛项目于 2026-12-11 立项。创建记录见 [GitHub](https://api.github.com/repos/mengqy2022/BoardCraft)，开发过程见[原始提交](https://github.com/mengqy2022/BoardCraft/commits/main/) 与[时间线](赛事开发时间线.md)。
- 参赛版独立运行。早期 boardcraft v3.0.2 的规则与测试、12 月 8 日和 10 日的素材及本次新增贡献均在 [provenance.json](provenance.json) 单列。继承内容保留原始日期。
- [历史案例和提示词](examples/README.md)保留 WorkBuddy 版本。[复现对照](repro_codex/README.md)记录各版原始数据。C 沿用原板几何，D 保留大量铜段，E 不同版本网络拓扑有差异，不作模型效率排名。
- [来源及许可](docs/SOURCES.md)列明原版电路、练习资料及自有开发范围。D、E 的上游再分发许可未独立核实。赛事资格与报名状态由主办方确认。
- [下一阶段建议](docs/ROADMAP.md) · [历史立项声明](参赛标的与合规声明.md) · [阶段验收表](目标验收表.md) · [开发记录](CHANGELOG.md)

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

在仓库根目录运行以下命令。安装 Pillow 可覆盖 GIF 解码测试。

```bash
python -m pip install Pillow
python -m unittest discover -s tests -p "test_*.py"
```

| # | 案例 | 运行命令 | 预期结果 |
|---|---|---|---|
| 1 | 规则自动路由 | `python tests/test_route_rules.py` | 10 个用例全部 OK，退出码 0 |
| 2 | PCB 阶段门槛校验 | `python tests/test_pcb_stage.py` | 1 个用例 OK，退出码 0；缺证据时正确判失败 |
| 3 | 原理图 DRC 实证核对 | `python tests/test_schematic_drc_evidence.py` | 从 `SCHEMATIC_REVIEW.md` 解析 DRC 记录：0 error / 0 短路 / 11 warn，且 15 个关键网名齐全 |
| 4 | 绘制能力工具自测 | `python tests/test_design_capabilities.py` | 19 项，含装配间隙、引脚映射、端点、阶段证据和过程帧 |
| 5 | 参赛版回归 | `python tests/test_contest_audit.py` | 16 项，含错网反例、规则内容过期、成品复核与 GIF |

案例 1、2 沿用上游测试，参赛版对路由实现做了扩展。案例 3～5 为本项目新增。单元测试通过表示工具按预期检出问题，工程是否可用须另审。

## 实战与开发资料

[Skill 入口](SKILL.md) · [规则清单](profiles/catalog.json) · [引脚与网络类约束](profiles/contest-examples.json) · [工具说明](tools/README.md) · [复核证据](evidence/contest-audit/results.json)

早期 STM32F103 实战保留了 [纯 CLI 画布](evidence/schematic_cli_raw.png)、[规则版画布](evidence/schematic_canvas.png)和 [DRC 审查记录](evidence/SCHEMATIC_REVIEW.md)。当时报告为 0 错误、11 条警告。新旧版本分别记录。

## 许可

自有文档与辅助代码按 [CC BY-SA 4.0](LICENSE.txt) 共享。第三方内容适用各自条款，C 例另见 [GPL 3.0](LICENSES/GPL-3.0.txt)。
