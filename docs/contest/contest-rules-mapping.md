# 赛事规则逐项映射（13 条核对项）

> **口径时点**：2027-01-01（对应 `HEAD=cad58ab`）。本文由 [参赛标的与合规声明](../赛事/参赛标的与合规声明.md)、[报名立项文案](../赛事/报名立项文案.md)、[目标验收表](../赛事/目标验收表.md)、[来源与许可](../SOURCES.md) 与 [provenance.json](../../provenance.json) 重编，不改写任何历史记录。
> **规则依据**：仅引用工作区已留存的官方条款摘录与活动页公告，见 [官方规则原件与条款摘录](official-rules-archive.md)。未取得书面答复的认定问题一律标 `NEEDS_ORGANIZER_CONFIRMATION`，不以推测代替官方口径。

| # | 核对项 | 当前状态 | 公开仓证据 | 待办 / 未验证 |
|---|---|---|---|---|
| 1 | 赛道选择 | **已提交**：AI Agent 赛道（Agent / Skill / Workflow） | [报名立项文案](../赛事/报名立项文案.md) 第一节 | 报名审核中（主办方客观状态） |
| 2 | 新立项要求（规则 02-1） | `NEEDS_ORGANIZER_CONFIRMATION`：立项日 2026-12-11、主体内容最早 2026-12-08，均在官方窗口 2026-12-03 起内；底座 `boardcraft v3.0.2` 为窗口前作者自有作品，如实披露为依赖而非参赛标的 | [参赛标的与合规声明](../赛事/参赛标的与合规声明.md) 第一节、[资格审查](eligibility-review.md)、[provenance.json](../../provenance.json) | C10 书面确认函定稿待本人发送并归档，见 [提交清单](submission-checklist.md) |
| 3 | GitHub 公开仓库 | **已满足**：`mengqy2022/BoardCraft` 2026-12-11 新建公开，提交历史连续；`origin/main=06c9d8f` 已推送，工作区 clean | [赛事开发时间线](../赛事/赛事开发时间线.md)、[CHANGELOG](../../CHANGELOG.md) | 评审期须保持公开可访问；MP4 不进公开仓 |
| 4 | 中文 README | **已满足**：[README.md](../../README.md) 中文首页含三代表案例、7 条核心能力、技术架构、Skill 接入、安装/测试与许可边界；[README_EN.md](../../README_EN.md) 同步 | [README.md](../../README.md) | GitHub About / Topics 未核对 |
| 5 | 目标验收表 | **已满足**：G-00～G-19 逐项记录，含状态、证据与未关闭项 | [目标验收表](../赛事/目标验收表.md)、[验收标准](acceptance-criteria.md) | G-10 已诚实降级为「表单字段真实，模型级兼容性未验证」 |
| 6 | 连续 Commit / PR | **已满足**：自 2026-12-11 起连续提交，无历史重写；本地与远端一致 `06c9d8f` | [赛事开发时间线](../赛事/赛事开发时间线.md)、`git log` | 评审期保持连续提交 |
| 7 | 至少三个可运行测试案例 | **已满足**：三最小案例 `test_route_rules` 10/10、`test_pcb_stage` 1/1、`test_schematic_drc_evidence` 4/4，另公开仓 223/298 单测 + 6/14 主检查 + `selfcheck.py` 8/8 PASS | [tests/classification.json](../../tests/classification.json)、[离线测试案例](../离线测试案例.md)、[tools/selfcheck.py](../../tools/selfcheck.py) | 完整 298/298 + 14/14 需恢复本地归档后复验，当前 `NOT_EXECUTED` |
| 8 | 演示视频 | **现行基线已定稿待本人发布**：静态背景版 v3，223.916667 秒 / 1920×1080 / 24 fps / H.264+AAC，SHA-256 `e41ed54ee7ee4a424cfe3c4b851aa9e69a9e6854bef73dfe96ada92360c78e9e`；封面 `BoardCraft_v3_clean_cover.png` SHA-256 `a4eaeb60875cf526ac2eff3ad44212296d5ae8c970187a9e20520acd6d8426dd`；MP4 属本地归档，不在公开仓，GitHub 侧只提供说明与待回填的 B 站链接 | [视频说明](../视频/视频说明.md)、[视频提交清单](video-submission-checklist.md) | C11 在 Bilibili 发布并 `@嘉立创 EDA`，链接回填 GitHub 说明与赛事页面独立视频链接字段；截止 2027-02-12 |
| 9 | 赛事话题 | **已满足**：README 顶部与视频说明均保留 `#嘉立创EDA AI生态热身赛` | [README.md](../../README.md)、[视频说明](../视频/视频说明.md) | B 站发布时标题、简介与标签栏均填 `#嘉立创EDA AI生态热身赛` |
| 10 | 模型接入 | **宿主级已实证**：通过 `lceda-pro` CLI `invoke` 驱动画布级 API，完成真实工程读写、DRC 与磁盘重开核对；非 EDA 插件 | [README.md](../../README.md) 第 7/8 节、[SKILL.md](../../SKILL.md)、[工具说明](../../tools/README.md) | 底层模型身份无法由宿主反推核验 |
| 11 | 多模型兼容性 | **部分完成**：统一条件 Case01–03 宿主级 3/3 PASS；腾讯 `hy4.1-flash` 模型级 3/3 PASS（宿主注入标识、非第三方盲测），OpenAI/Codex 与历史混写轮次 `NOT_TESTED` | [model-compatibility/README.md](../../model-compatibility/README.md)、[兼容性矩阵](../../model-compatibility/reports/compatibility-matrix.md)、[模型兼容性证据](model-compatibility-evidence.md) | 需可核验底层模型标识的宿主按同一套件补跑；禁止按宿主轮次标 PASS |
| 12 | 第三方许可 | **已满足**：仓库自有内容 CC BY-SA 4.0；C 例目录级 GPL 3.0 边界、D/E 原题包不分发、供应商资料保留原权利人条款 | [LICENSE.txt](../../LICENSE.txt)、[SOURCES.md](../SOURCES.md)、[来源与归属](originality-and-provenance.md) | 官方规则原件如由用户提供可补存至 [官方规则存档](official-rules-archive.md) |
| 13 | 原创性和来源披露 | **已满足**：`provenance.json` 与 `SOURCES.md` 分层披露底座、原创增量、复用边界与继承日期；含完整四列新旧功能差异表 | [provenance.json](../../provenance.json)、[SOURCES.md](../SOURCES.md)、[来源与归属](originality-and-provenance.md) | 新旧功能差异表见 `originality-and-provenance.md` 第三节 |

## 状态分级纪律

本文件沿用四级状态：`PASS` / `PARTIAL` / `FAILED` / `NOT_EXECUTED`；需主办方解释项另用 `NEEDS_ORGANIZER_CONFIRMATION`。任何未实际执行的检查不写「通过」，历史结论按原日期保留不改写。
