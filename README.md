<div align="center">

# BoardCraft 板匠

**让嘉立创 EDA 的工程检查有据可查**

[观看 3 分 44 秒软件介绍（Bilibili · BV17RmMzsEWs）](https://www.bilibili.com/video/BV17RmMzsEWs/) · [交互评审页 · 3 分钟导览](review/index.html) · [故障实验室](review/lab.html) · [English](README_EN.md)

> 现行发布基线与完整 SHA-256 登记见第 3 节；本仓库仅提供说明与时间轴，不保存 MP4。

`boardcraft-contest v1.0.0`　·　AI Agent 赛道　·　#嘉立创EDA AI生态热身赛

[![BoardCraft offline evidence](https://github.com/mengqy2022/BoardCraft/actions/workflows/contest-review.yml/badge.svg)](https://github.com/mengqy2022/BoardCraft/actions/workflows/contest-review.yml)

</div>

> 面向用 AI 辅助绘制原理图与 PCB 的硬件开发者：输入工程与检查清单，输出结构化检查报告；缺证据即阻断，不冒充通过。仅提供绘图与静态设计检查，不含投板前实物测试、板厂原件或制造放行。

## 1. 快速开始 · 复现说明

安装（Python 3.10+，离线复现无需打开 EDA 或登录账号）：

```sh
git clone https://github.com/mengqy2022/BoardCraft.git
cd BoardCraft
python -m pip install Pillow "shapely>=2,<3" scipy
```

在仓库根目录依次运行 **3 个最小可运行测试案例**（预期输出已实测核对）：

| # | 案例 | 命令 | 预期结果 |
|---|---|---|---|
| 1 | 规则自动路由 | `python tests/test_route_rules.py` | `Ran 10 tests ... OK`，退出码 0 |
| 2 | PCB 阶段门槛 | `python tests/test_pcb_stage.py` | `Ran 1 test ... OK`，退出码 0；缺证据正确判失败 |
| 3 | 原理图 DRC 实证 | `python tests/test_schematic_drc_evidence.py` | `Ran 4 tests ... OK`，0 error / 0 短路 / 11 warn，15 个关键网名齐全 |

全量复验与统一入口：

```sh
PYTHONPATH=tests python -B -m unittest test_blue_route_apply test_blue_route_candidate \
  test_boardcraft_live test_check_v09_review test_contest_audit test_design_capabilities \
  test_eda_cli test_eda_driver test_electrical test_p03_gates test_part_discover \
  test_pcb_stage test_quality test_route_rules test_rule_map test_schematic_drc_evidence  # 223 项，OK
python -B tools/boardcraft.py doctor                             # 离线依赖与原生 CLI 环境自检
python -B tools/boardcraft.py check --coverage                   # 86 条规则映射 + 9 条机械规则
python -B tools/boardcraft.py live --project <工程.eprj3> --out ../live-out --evaluate
python -B tools/selfcheck.py                            # 修改后 8 项统一自检（--quick 仅静态 6 项）
```

测试按 `tests/classification.json` 契约分为 `unit` / `integration` / `agent_e2e` 三层（不移动原测试文件，因打包清单与 CI 按原路径引用），分层说明见 [tests/unit/](tests/unit/README.md)、[tests/integration/](tests/integration/README.md)、[tests/agent_e2e/](tests/agent_e2e/README.md)。

`live` 依赖嘉立创 EDA 专业版原生 `lceda-pro` CLI，按 `--cli` → `LCEDA_PRO_CLI` → `PATH` → 常见安装目录自动定位；`--out` 须为工程目录外的新目录，`production_release` 恒为 `false`。离线复现与 CI 无需 EDA。

**公开仓与本地归档的分工**：为控制网络下载体积，公开仓只保留必须代码源、核心配置、测试与三个核心案例主工程；演示视频、逐帧证据与开发线归档保存在本地，不随公开仓分发。公开仓 CI（`.github/workflows/contest-review.yml`）复跑 223 项单测与 6 条源码级检查；依赖归档证据的 7 个测试模块与 8 条集成检查在公开仓明确标记为 `NOT_EXECUTED`（不伪造 PASS、不放宽检查器），完整 **298/298 单测与 14/14 主检查**在本地归档恢复后验证，详见 Phase 3 报告（本地归档：docs/audit/phase3-report.md） 与 本地归档说明（本地归档：docs/audit/LOCAL_ARCHIVE.md）。工具分层索引见 [tools/README.md](tools/README.md)，完整测试案例见 [docs/离线测试案例.md](docs/离线测试案例.md)。浅克隆可用 `git clone --depth 1 https://github.com/mengqy2022/BoardCraft.git`。

## 2. 三个核心案例

首页只突出以下三个代表案例；三者的原生工程、结构化证据与解读文档均在公开仓内，命令已在公开仓实测通过。依赖本地归档的深度门禁见各案例 README（`NOT_EXECUTED`，不伪造 PASS）。

| 案例 | 证明目标 | 公开仓入口 | 一键复现（实测） | 边界 |
|---|---|---|---|---|
| **主案例 · STM32F103C8T6 最小系统** | 读取工程、理解原理图、识别关键电气问题并形成验收证据 | [案例 README](examples/B_STM32_MinSys/README.md) · [原生工程](examples/B_STM32_MinSys/repro_codex/BoardCraft_B_Codex/BoardCraft_B_Codex.eprj3) · [原理图审查](evidence/SCHEMATIC_REVIEW.md) | `python -B tests/test_schematic_drc_evidence.py`（4 tests OK）；`python -B tools/electrical.py --check` | DRC 结论取自历史证据，非本次在线执行；样机未测 |
| **负例 · D 系列 0–20 mA 错网** | 证明不止查几何/DRC，还能检出「DRC 0 / 飞线 0 仍错接 +3V3」的电气语义错误 | [案例 README](examples/D_0_20mA/README.md) · [原生工程](examples/D_0_20mA/repro_codex/BoardCraft_D_Codex/BoardCraft_D_Codex.eprj3) · [错网证据](examples/D_0_20mA/repro_codex/evidence/geometry.json) | `python -B tools/boardcraft.py check --coverage`；`python -B tests/test_rule_map.py` | **原样 D 严禁投板或上电**，仅作设计方法核验 |
| **进阶 · Pulse R2 原创板** | 规则与检查器可迁移到其他原创复杂工程，形成设计—修订—验收闭环 | [案例 README](examples/F_Pulse_R2/README.md) · [原生工程](examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/BoardCraft_F_Pulse_R2.eprj3) · [主评审页](review/index.html) | `python -B tools/pulse_preflight.py --r2 --check`；`python -B tools/electrical.py --check` | `preflight.json` 为 `needs_review`，不含实物与制造放行 |

## 3. 功能演示 · 软件介绍主片

现行发布主片为静态背景版 v3（223.916667 秒 / 1920×1080 / 24 fps / 5374 帧 / H.264 + AAC 48 kHz stereo，82,978,967 B，SHA-256 `e41ed54ee7ee4a424cfe3c4b851aa9e69a9e6854bef73dfe96ada92360c78e9e`；封面 `BoardCraft_v3_clean_cover.png`，SHA-256 `a4eaeb60875cf526ac2eff3ad44212296d5ae8c970187a9e20520acd6d8426dd`），位于本地归档 `E:/BoardCraft-Local-Evidence-20261230/BoardCraft_v3_视觉整改交付包/`，8 文件完整 SHA 登记见同目录 `现行发布基线_SHA登记.md`。该版为初版 v3 的视觉包装修订（封面重排 + 静态深蓝渐变背景，AAC 音轨流复制、旁白字幕时间轴未改），仅提供绘图与静态设计检查，不含实物测试与制造放行。主片已发布在 Bilibili：[https://www.bilibili.com/video/BV17RmMzsEWs/](https://www.bilibili.com/video/BV17RmMzsEWs/)（BV 号 `BV17RmMzsEWs`，2027-01-02 17:09:21）；赛事活动页「项目演示视频」独立链接字段与 GitHub 仓库地址为两个独立必填项，活动页正式提交回执待补，本仓库只提供说明与时间轴、不保存 MP4。**评委速览（B 站时间点直达）**：[00:00 真实 D 例错网开屏](https://www.bilibili.com/video/BV17RmMzsEWs/?t=0) · [01:30 故障实验室注入错网、定位 U2.47](https://www.bilibili.com/video/BV17RmMzsEWs/?t=90) · [02:50 一键部署与三条最小案例](https://www.bilibili.com/video/BV17RmMzsEWs/?t=170)。[时间轴与发布简介](docs/视频/视频说明.md) · [复现录制脚本](scripts/render_software_intro.py)

历史 v1 主片（非现行发布）：223.91 秒 / 1600×900 / H.264 + AAC 中文配音与烧录字幕 / 2685 帧 / SHA-256 `0a52162b…68c7`，由真实错网开屏动画、浏览器操作截帧、CLI 实录与实测数据卡合成，完整成片保存在本地归档；初版 v3（`c6df7348…acf4cff`）亦保留为历史归档。

| 官方演示要求 | 影片落点（可核验） |
|---|---|
| 开篇动画（引出品牌） | 00–21 秒：真实 D 例「DRC 0 error / 飞线 0 仍有 U6.7 错接 +3V3」→ 86 条规则映射 / 9 条机械判据扫描锁定 → 绿色检查锚点收束为「BoardCraft 板匠」与话题 |
| 使用场景（用户 / 场景 / 问题） | 21–39 秒：AI 辅助画板开发者，解决「画完不知道对不对」；Pulse R2 温度板，36 器件 / 22 网络 / 10 组检查 |
| 真实输入、操作与结果 | 39–90 秒：`check --coverage`、`judge_demo.py`、`pulse_lab.py --check` 与 R1/R2 修订、逐脚去耦追踪；170–205 秒：`git clone` + `pip install`、三例实测预期与 `live --help` |
| 条件变化与异常处理 | 90–109 秒：注入电源错网定位 U2.47 应接 GND 并恢复；109–124 秒：缺输入返回 `blocked=1` / `HOLD` |
| 完成情况、限制与复现 | 124–170 秒：293 项单测、14 条 CI、五例几何对照（工程成品按金标准可判 B/C/E Codex 胜，铜线段数不作评分，模型能力不排名）；仅静态设计检查；复现见第 1 节 |

## 4. 交互演示一览

HTML 解压后双击即可离线使用；逐项讲解、数据与离线复核命令见 [展示案例详解](docs/展示案例详解.md)。

| 演示 | 入口 | 说明文档 |
|---|---|---|
| Pulse R2 主评审页（对比 / 去耦 / 体验） | [review/index.html](review/index.html) | examples/F_Pulse_R2/README.md（本地归档，不在公开仓） |
| 八维 PCB 质量评估与线宽实验 | [review/quality.html](review/quality.html) | [docs/PCB质量评估.md](docs/PCB质量评估.md) |
| 五份工程电气评审（逐脚去耦 / 回流） | [review/electrical-suite.html](review/electrical-suite.html) | [docs/跨工程电气评审.md](docs/跨工程电气评审.md) |
| 故障实验室（注入 / 定位 / 恢复） | [review/lab.html](review/lab.html) | [docs/故障实验室.md](docs/故障实验室.md) |
| A / B 跨板线宽对照 | [review/transfer.html](review/transfer.html) | [docs/跨板验证.md](docs/跨板验证.md) |
| B R2 供电、晶振与修订对照 | [review/b-electrical.html](review/b-electrical.html) | examples/B_STM32_R2/README.md（本地归档，不在公开仓） |

## 5. 扩展案例与历史对照组

以下为第 2 节三核心案例之外的历史对照组与扩展案例，保留原始记录与 Git 历史，不作为首页主推案例；其过程快照与逐帧证据保存在本地归档。

| 工程 | 展示能力 | 已知限制 |
|---|---|---|
| A · 5 V 按键 LED（本地归档：examples/A_Button_LED/repro_codex/README.md） | 供电、极性、限流、接地 | J1 供应商属性待核 |
| B · STM32F103（本地归档：examples/B_STM32_MinSys/repro_codex/README.md） | 功能分区、19 元件布局走线 | 晶体 Y1.2 标注与 USB 单脚预留待核 |
| C · GD32E230（本地归档：examples/C_GD32_4Layer/repro_codex/README.md） | 四层对照回到双层 | 保留大量原板几何，3 个单脚网络 |
| D · 0–20 mA（本地归档：examples/D_0_20mA/repro_codex/README.md） / U6 GND 修正（本地归档：examples/D_0_20mA/repro_codex/U6_GND/README.md） | 电源脚错网正反例（DRC 0 仍错接 +3V3） | 原样严禁上电，修正版未实测 |
| E · STM32G474（本地归档：examples/E_STM32G474RET6/repro_codex/README.md） | 7 个电源网络与两组 USB 端点 | 练习题复现，电源与高速性能待核 |

## 6. 核心能力（7 条）

| # | 能力 | 公开仓可核验落点 | 边界 |
|---|---|---|---|
| 1 | 硬件工程理解 | [B 主案例](examples/B_STM32_MinSys/README.md)、[原理图审查](evidence/SCHEMATIC_REVIEW.md)、[E2E Case01](model-compatibility/runs/Case01-host-20261230.json) | 基于真实工程与已保存证据理解器件、网络与关键电气关系；不替代工程判断 |
| 2 | 原理图和 PCB 分析 | [质量评估页](review/quality.html)、[PCB 质量评估](docs/PCB质量评估.md)、[电气评审](review/electrical-suite.html) | 八维 29 项质量检查与逐脚供电/回流分析；约束或证据不齐时不下总分排名 |
| 3 | 电气规则检查 | [86 条规则映射](tools/README.md#规则映射与单一检查入口f4)、`profiles/catalog.json`、`python -B tools/boardcraft.py check --coverage` | 86 条规则中 9 条可机械判定，其余 77 条明确交人工/资料/专项/实测 |
| 4 | 工程缺陷定位 | [D 错网负例](examples/D_0_20mA/README.md)（DRC 0 / 飞线 0 仍把 U6.7 接 `+3V3`）、[故障实验室](docs/故障实验室.md) | **原样 D 严禁投板或上电**；只用于设计方法核验 |
| 5 | EDA 工具调用 | [通用会话驱动](tools/README.md#通用会话驱动层f1)、`tools/boardcraft.py live`、`references/eda-cli-driving.md` | 经原生 `lceda-pro` CLI 在独立副本操作；不触碰用户 `origin:user` 会话 |
| 6 | 结构化验收 | [证据闭环方法](references/evidence-loop.md)、`tools/contest_audit.py`、[16 字段记录 Schema](model-compatibility/schema/run-record.schema.json)、[E2E Case03](model-compatibility/runs/Case03-host-20261230.json) | 缺证据即 `blocked` / `NOT_EXECUTED`；`production_release` 恒为 `false` |
| 7 | 多模型 Agent 兼容 | [统一条件 E2E 框架](model-compatibility/README.md)、[兼容性矩阵](model-compatibility/reports/compatibility-matrix.md)、[接入模板](model-compatibility/providers/provider-template.json) | 宿主级三案例 PASS；腾讯 `hy4.1-flash` 模型级 3/3 PASS（宿主注入标识、非第三方盲测）；OpenAI/Codex 与历史混写轮次仍 `NOT_TESTED`；禁止按宿主轮次推测模型能力 |

## 7. 技术架构

| 层 | 组件与路径 | 职责 |
|---|---|---|
| Agent 契约层 | [SKILL.md](SKILL.md)、`references/`、`profiles/catalog.json`、`provenance.json` | 定义工作流、规则目录、来源归属与许可边界 |
| 统一入口与工具层 | `tools/boardcraft.py`（`doctor` / `check` / `live`）；按契约分 F1 会话、F2 门禁、F3 器件发现、F4 规则映射、F5 实机编排，以及质量/电气/绘制检查 | 离线规则映射、实机串行编排、结构化报告；分层索引见 [tools/README.md](tools/README.md) |
| 证据与展示层 | `evidence/`、`examples/`（三核心案例原生工程与结构化 JSON）、`review/*.html`、`docs/` | 离线可浏览的评审页、逐项证据与能力边界说明 |
| 复验与兼容层 | `.github/workflows/contest-review.yml`、`model-compatibility/run_suite.py`、16 字段 Schema 与三案例定义 | 源码级 CI 与统一条件 E2E 一键复跑；宿主级/模型级分层记录 |

数据流：读取原生工程与已保存证据 → 规则路由与 86 条声明式映射 → 需要实机时由 F1 在独立 CLI 副本执行画布操作与 DRC → 输出结构化报告（含 `blocked` / `needs_review` / `production_release: false`）→ 归档到 JSON 与离线 HTML 评审页 → 统一条件 E2E 复核。

运行依赖：Python 3.10+；离线必需 `Pillow`、`shapely>=2,<3`、`scipy`；实机另需嘉立创 EDA 专业版原生 `lceda-pro` CLI（按 `--cli` → `LCEDA_PRO_CLI` → `PATH` → 常见安装目录定位）；浏览器录制复核另需 `websockets` 与 Chrome/ffmpeg（可选，不影响离线单测与规则检查）。

## 8. Agent Skill 接入方式

本仓库根目录本身即 Skill 目录（`boardcraft-contest v1.0.0`），直接复制不需要打包或再生成：

1. 克隆或解压本仓库，确认根目录同时包含 [SKILL.md](SKILL.md) 与 [provenance.json](provenance.json)。
2. 将仓库根目录复制为宿主技能目录下的 `boardcraft-contest`：
   - **WorkBuddy**：`~/.workbuddy/skills/boardcraft-contest`（项目级 `<workspace>/.workbuddy/skills/boardcraft-contest`）
   - **Codex**：`~/.codex/skills/boardcraft-contest`
   - **Claude Code**：`~/.claude/skills/boardcraft-contest`（项目级 `<project>/.claude/skills/boardcraft-contest`）

   具体目录以所用宿主的实际技能加载路径为准；若目标已存在同名 skill，先停下询问，不静默覆盖。
3. 安装后自检：`python tools/boardcraft.py doctor`（检查 Python 依赖与原生 CLI 发现结果）。调用时按 [SKILL.md](SKILL.md) 的「开始与声明」先读能力边界与适用参考，并声明版本和本次适用规则/阶段。
4. 模型级验证：复制 [provider-template.json](model-compatibility/providers/provider-template.json) 填写可核验的厂商、模型、版本、宿主与接入协议，再按 [模型兼容性说明](model-compatibility/README.md) 跑 `python -B model-compatibility/run_suite.py`；底层模型身份未核验时保留 `NOT_TESTED`；已核验模型须附身份来源与非盲测说明。

## 9. 文档导航

| 分类 | 入口 |
|---|---|
| 赛事合规与最终交付 | [规则映射](docs/contest/contest-rules-mapping.md) · [资格审查](docs/contest/eligibility-review.md) · [提交清单](docs/contest/submission-checklist.md) · [验收标准](docs/contest/acceptance-criteria.md) · [模型兼容性证据](docs/contest/model-compatibility-evidence.md) · [来源与归属](docs/contest/originality-and-provenance.md) · [视频提交清单](docs/contest/video-submission-checklist.md) · [合规报告](docs/contest/contest-compliance-report.md) · [模型兼容性报告](docs/contest/model-compatibility-report.md) · [验收报告](docs/contest/acceptance-report.md) |
| 架构与运行 | [技术架构](docs/architecture.md) · [安装与环境](docs/installation.md) · [使用说明](docs/usage.md) · [限制与未验证项](docs/limitations.md) · [最终审计](docs/audit/final-audit-report.md) · [最终清理](docs/audit/final-cleanup-report.md) · [最终文件清单](docs/audit/final-file-list.txt) · [最终 SHA256](docs/audit/sha256-manifest-final.txt) |
| 赛事交付 | 赛事交付包（本地归档：赛事交付包/README.md）（C11 发布文案/简介/封面、跨模型结论详版（本地归档：赛事交付包/跨模型结论_详版.md）、规则 02-1 脱敏说明（本地归档：赛事交付包/C10_规则02-1认定口径说明.md）） · [目标验收表](docs/赛事/目标验收表.md) · [合规声明](docs/赛事/参赛标的与合规声明.md) · [开发时间线](docs/赛事/赛事开发时间线.md) · [立项文案](docs/赛事/报名立项文案.md) |
| 演示与视频 | [展示案例详解](docs/展示案例详解.md) · [视频说明与时间轴](docs/视频/视频说明.md) · [视频脚本](docs/视频/视频脚本.md) |
| 规则与评审 | [能力边界与功能状态](docs/能力边界与功能状态.md) · [评审指南](docs/评审指南.md) · [下一阶段建议](docs/ROADMAP.md) · [质检与触发边界](docs/质检与触发边界.md) · [离线测试案例](docs/离线测试案例.md) · [来源清单](docs/SOURCES.md) |
| 开发记录与证据 | [CHANGELOG](CHANGELOG.md) · 开发线证据（64 目录）（本地归档：开发线证据/README.md） · [provenance.json](provenance.json) · [离线结果](evidence/contest-audit/README.md) |
| 安装与配置 | [SKILL.md](SKILL.md) · [工具说明](tools/README.md) · [8 项自检](tools/selfcheck.py) · [测试三层分类](tests/classification.json) · [规则清单](profiles/catalog.json) · [引脚与网络类约束](profiles/contest-examples.json) |

参赛项目于 2026-12-11 立项，截至 2026-12-30 整改前 `HEAD=83392f1` 累计 101 次连续提交，过程见[原始提交](https://github.com/mengqy2022/BoardCraft/commits/main/)与[时间线](docs/赛事/赛事开发时间线.md)。历史案例与提示词见 [examples/README.md](examples/README.md)，各版原始对照见 repro_codex/README.md（本地归档，不在公开仓）。Agent Skill 多宿主安装步骤见第 8 节。

## 10. 模型兼容性与统一条件 E2E

按 Phase 6 分层记录厂商、模型、模型版本、Agent 宿主、Agent 产品、Skill 接入方式与工具调用协议，完整规范见 [model-compatibility/README.md](model-compatibility/README.md) 与 [16 字段 Schema](model-compatibility/schema/run-record.schema.json)。

| 层次 | 当前状态 |
|---|---|
| 模型级（腾讯 `hy4.1-flash`，2027-01-01） | **3/3 PASS**——身份来自 `CODEBUDDY_CURRENT_MODEL_ID` 宿主运行时注入，Case01–03 全部机器检查通过；属宿主自证、非第三方盲测，16 字段记录见 [兼容性矩阵](model-compatibility/reports/compatibility-matrix.md) 第 2 节 |
| 模型级（OpenAI/Codex、历史表单混写轮次） | **NOT_TESTED**——表单原文将厂商/声称模型与 Agent 产品混写，底层模型身份未核验，禁止按宿主轮次或宣传资料标 PASS |
| 宿主级（统一条件 E2E，WorkBuddy 宿主） | **Case01 工程理解 / Case02 工程修改 / Case03 闭环验收均 PASS**（`model-compatibility-suite-v1`，同一 BoardCraft `1.0.0@ecb61df`、同一 EDA `4.1.128.eafc08c8`、同一组提示词与验收标准） |

宿主级实测包含：在 D 例独立副本上经 EDA CLI 把 U6.7 从 `+3V3` 改为 `GND` 并保存，销毁会话从磁盘重开核对 U6.7 原理图/PCB 均 `GND`、原理图 0 error、PCB DRC 0、飞线 0，原始输入工程哈希零变化。详见 [兼容性矩阵](model-compatibility/reports/compatibility-matrix.md)、[E2E 汇总](model-compatibility/reports/e2e-summary.json) 与运行命令 `python -B model-compatibility/run_suite.py`。

## 11. 许可与边界

| 范围 | 许可 / 条款 |
|---|---|
| 仓库自有文档、规则与辅助代码 | [CC BY-SA 4.0](LICENSE.txt) |
| `examples/C_GD32_4Layer/repro_codex/BoardCraft_C_Codex/` | 上游 GPL 3.0（本地归档：LICENSES/GPL-3.0.txt），仅该目录按上游条件提供 |
| 嘉立创 EDA 库对象、器件封装、厂商规格与外部工具 | 各自权利人条款；随复现工程附带不构成重新授权 |
| 例子 D/E 原题包、原考试工程、供应商 PDF、用户附件 | 不随公开仓分发，未取得独立再分发授权文本 |
| `examples/F_Pulse/Pulse_R1_Review.zip`、`examples/F_Pulse_R2/Pulse_R2_Review.zip` | 历史评审包，仅作设计记录归档，非软件交付条件或制造放行依据 |

GitHub 自动许可识别可能显示 `NOASSERTION`，以上目录级声明与[来源清单](docs/SOURCES.md)为准；赛事资格与报名状态由主办方确认。
