<div align="center">

# BoardCraft 板匠

**让嘉立创 EDA 的工程检查有据可查**

软件介绍主片按赛事提交页的视频链接单独查看（不在本仓库保存） · [交互评审页](review/index.html) · [故障实验室](review/lab.html) · [English](README_EN.md)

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
```

`live` 依赖嘉立创 EDA 专业版原生 `lceda-pro` CLI，按 `--cli` → `LCEDA_PRO_CLI` → `PATH` → 常见安装目录自动定位；`--out` 须为工程目录外的新目录，`production_release` 恒为 `false`。离线复现与 CI 无需 EDA。

**公开仓与本地归档的分工**：为控制网络下载体积，公开仓只保留必须代码源、核心配置、测试与三个核心案例主工程；演示视频、逐帧证据与开发线归档保存在本地，不随公开仓分发。公开仓 CI（`.github/workflows/contest-review.yml`）复跑 223 项单测与 6 条源码级检查；依赖归档证据的 7 个测试模块与 8 条集成检查在公开仓明确标记为 `NOT_EXECUTED`（不伪造 PASS、不放宽检查器），完整 **298/298 单测与 14/14 主检查**在本地归档恢复后验证，详见 Phase 3 报告（本地归档：docs/audit/phase3-report.md） 与 本地归档说明（本地归档：docs/audit/LOCAL_ARCHIVE.md）。工具分层索引见 [tools/README.md](tools/README.md)，完整测试案例见 [docs/离线测试案例.md](docs/离线测试案例.md)。浅克隆可用 `git clone --depth 1 https://github.com/mengqy2022/BoardCraft.git`。

## 2. 功能演示 · 软件介绍主片

主片按赛事提交页面的「项目演示视频」链接单独查看（不在本仓库保存，赛事表单中 GitHub 仓库地址与视频链接为独立字段）。[时间轴与发布简介](docs/视频/视频说明.md) · [复现录制脚本](scripts/render_software_intro.py)

223.91 秒 / 1600×900 / H.264 + AAC 中文配音与烧录字幕 / 2685 帧 / SHA-256 `0a52162b…68c7`；由真实错网开屏动画、浏览器操作截帧、CLI 实录与实测数据卡合成，完整成片保存在本地归档。

| 官方演示要求 | 影片落点（可核验） |
|---|---|
| 开篇动画（引出品牌） | 00–21 秒：真实 D 例「DRC 0 error / 飞线 0 仍有 U6.7 错接 +3V3」→ 86 条规则映射 / 9 条机械判据扫描锁定 → 绿色检查锚点收束为「BoardCraft 板匠」与话题 |
| 使用场景（用户 / 场景 / 问题） | 21–39 秒：AI 辅助画板开发者，解决「画完不知道对不对」；Pulse R2 温度板，36 器件 / 22 网络 / 10 组检查 |
| 真实输入、操作与结果 | 39–90 秒：`check --coverage`、`judge_demo.py`、`pulse_lab.py --check` 与 R1/R2 修订、逐脚去耦追踪；170–205 秒：`git clone` + `pip install`、三例实测预期与 `live --help` |
| 条件变化与异常处理 | 90–109 秒：注入电源错网定位 U2.47 应接 GND 并恢复；109–124 秒：缺输入返回 `blocked=1` / `HOLD` |
| 完成情况、限制与复现 | 124–170 秒：293 项单测、14 条 CI、五例几何对照（工程成品按金标准可判 B/C/E Codex 胜，铜线段数不作评分，模型能力不排名）；仅静态设计检查；复现见第 1 节 |

## 3. 交互演示一览

HTML 解压后双击即可离线使用；逐项讲解、数据与离线复核命令见 [展示案例详解](docs/展示案例详解.md)。

| 演示 | 入口 | 说明文档 |
|---|---|---|
| Pulse R2 主评审页（对比 / 去耦 / 体验） | [review/index.html](review/index.html) | examples/F_Pulse_R2/README.md（本地归档，不在公开仓） |
| 八维 PCB 质量评估与线宽实验 | [review/quality.html](review/quality.html) | [docs/PCB质量评估.md](docs/PCB质量评估.md) |
| 五份工程电气评审（逐脚去耦 / 回流） | [review/electrical-suite.html](review/electrical-suite.html) | [docs/跨工程电气评审.md](docs/跨工程电气评审.md) |
| 故障实验室（注入 / 定位 / 恢复） | [review/lab.html](review/lab.html) | [docs/故障实验室.md](docs/故障实验室.md) |
| A / B 跨板线宽对照 | [review/transfer.html](review/transfer.html) | [docs/跨板验证.md](docs/跨板验证.md) |
| B R2 供电、晶振与修订对照 | [review/b-electrical.html](review/b-electrical.html) | examples/B_STM32_R2/README.md（本地归档，不在公开仓） |

## 4. 历史对照组 · 五例六套快照

| 工程 | 展示能力 | 已知限制 |
|---|---|---|
| A · 5 V 按键 LED（本地归档：examples/A_Button_LED/repro_codex/README.md） | 供电、极性、限流、接地 | J1 供应商属性待核 |
| B · STM32F103（本地归档：examples/B_STM32_MinSys/repro_codex/README.md） | 功能分区、19 元件布局走线 | 晶体 Y1.2 标注与 USB 单脚预留待核 |
| C · GD32E230（本地归档：examples/C_GD32_4Layer/repro_codex/README.md） | 四层对照回到双层 | 保留大量原板几何，3 个单脚网络 |
| D · 0–20 mA（本地归档：examples/D_0_20mA/repro_codex/README.md） / U6 GND 修正（本地归档：examples/D_0_20mA/repro_codex/U6_GND/README.md） | 电源脚错网正反例（DRC 0 仍错接 +3V3） | 原样严禁上电，修正版未实测 |
| E · STM32G474（本地归档：examples/E_STM32G474RET6/repro_codex/README.md） | 7 个电源网络与两组 USB 端点 | 练习题复现，电源与高速性能待核 |

## 5. 文档导航

| 分类 | 入口 |
|---|---|
| 赛事交付 | 赛事交付包（本地归档：赛事交付包/README.md）（C11 发布文案/简介/封面、跨模型结论详版（本地归档：赛事交付包/跨模型结论_详版.md）、规则 02-1 脱敏说明（本地归档：赛事交付包/C10_规则02-1认定口径说明.md）） · [目标验收表](docs/赛事/目标验收表.md) · [合规声明](docs/赛事/参赛标的与合规声明.md) · [开发时间线](docs/赛事/赛事开发时间线.md) · [立项文案](docs/赛事/报名立项文案.md) |
| 演示与视频 | [展示案例详解](docs/展示案例详解.md) · [视频说明与时间轴](docs/视频/视频说明.md) · [视频脚本](docs/视频/视频脚本.md) |
| 规则与评审 | [能力边界与功能状态](docs/能力边界与功能状态.md) · [评审指南](docs/评审指南.md) · [下一阶段建议](docs/ROADMAP.md) · [质检与触发边界](docs/质检与触发边界.md) · [离线测试案例](docs/离线测试案例.md) · [来源清单](docs/SOURCES.md) |
| 开发记录与证据 | [CHANGELOG](CHANGELOG.md) · 开发线证据（64 目录）（本地归档：开发线证据/README.md） · [provenance.json](provenance.json) · [离线结果](evidence/contest-audit/README.md) |
| 安装与配置 | [SKILL.md](SKILL.md) · [工具说明](tools/README.md) · [规则清单](profiles/catalog.json) · [引脚与网络类约束](profiles/contest-examples.json) |

参赛项目于 2026-12-11 立项，截至 2026-12-30 整改前 `HEAD=83392f1` 累计 101 次连续提交，过程见[原始提交](https://github.com/mengqy2022/BoardCraft/commits/main/)与[时间线](docs/赛事/赛事开发时间线.md)。历史案例与提示词见 [examples/README.md](examples/README.md)，各版原始对照见 repro_codex/README.md（本地归档，不在公开仓）。把本仓库根目录作为 `boardcraft-contest` 安装时须直接包含 [SKILL.md](SKILL.md) 与 [provenance.json](provenance.json)。

## 6. 许可与边界

| 范围 | 许可 / 条款 |
|---|---|
| 仓库自有文档、规则与辅助代码 | [CC BY-SA 4.0](LICENSE.txt) |
| `examples/C_GD32_4Layer/repro_codex/BoardCraft_C_Codex/` | 上游 GPL 3.0（本地归档：LICENSES/GPL-3.0.txt），仅该目录按上游条件提供 |
| 嘉立创 EDA 库对象、器件封装、厂商规格与外部工具 | 各自权利人条款；随复现工程附带不构成重新授权 |
| 例子 D/E 原题包、原考试工程、供应商 PDF、用户附件 | 不随公开仓分发，未取得独立再分发授权文本 |
| `examples/F_Pulse/Pulse_R1_Review.zip`、`examples/F_Pulse_R2/Pulse_R2_Review.zip` | 历史评审包，仅作设计记录归档，非软件交付条件或制造放行依据 |

GitHub 自动许可识别可能显示 `NOASSERTION`，以上目录级声明与[来源清单](docs/SOURCES.md)为准；赛事资格与报名状态由主办方确认。
