# 赛事提交清单与本人操作项

> **口径时点**：2027-01-01（`HEAD=06c9d8f`）。提交截止 **2027-02-12**（活动页公告，外部事实）。
> **依据**：[目标验收表](../赛事/目标验收表.md)、[参赛标的与合规声明](../赛事/参赛标的与合规声明.md)、[视频提交清单](video-submission-checklist.md)、[官方规则原件与条款摘录](official-rules-archive.md)。

## 1. 软件侧已完成（可核验）

| 项 | 状态 | 证据 |
|---|---|---|
| 中文 README / 英文 README / 目标验收表 / 报名立项文案 | 完成 | [README.md](../../README.md)、[README_EN.md](../../README_EN.md)、[目标验收表](../赛事/目标验收表.md)、[报名立项文案](../赛事/报名立项文案.md) |
| 三代表案例公开仓说明 | 完成 | [B_STM32_MinSys](../../examples/B_STM32_MinSys/README.md)、[D_0_20mA](../../examples/D_0_20mA/README.md)、[F_Pulse_R2](../../examples/F_Pulse_R2/README.md) |
| 核心能力、架构、多宿主 Skill 接入、依赖与安装 | 完成 | [README.md](../../README.md) 第 6–8 节、[SKILL.md](../../SKILL.md)、[installation.md](../installation.md) |
| 规则映射、资格审查、验收标准、来源披露、模型兼容证据 | 完成 | [contest-rules-mapping.md](contest-rules-mapping.md)、[eligibility-review.md](eligibility-review.md)、[acceptance-criteria.md](acceptance-criteria.md)、[originality-and-provenance.md](originality-and-provenance.md)、[model-compatibility-evidence.md](model-compatibility-evidence.md) |
| 三案例统一条件 E2E（宿主级） | 3/3 PASS | [兼容性矩阵](../../model-compatibility/reports/compatibility-matrix.md)、[E2E 汇总](../../model-compatibility/reports/e2e-summary.json) |
| 八项统一自检与离线单测 | 8/8 PASS；223/223 单测 | [tools/selfcheck.py](../../tools/selfcheck.py)、[验收报告](acceptance-report.md) |
| 最终文件清单与 SHA256 | 完成 | [final-file-list.txt](../audit/final-file-list.txt)、[sha256-manifest-final.txt](../audit/sha256-manifest-final.txt) |

## 2. 必须由参赛者本人完成（软件侧不能代劳）

| # | 操作 | 当前状态 | 截止 |
|---|---|---|---|
| **C10** | 向主办方发送规则 02-1 认定口径书面确认函并归档答复 | 定稿未外发；收件渠道与报名客编需本人填写；标记 `NEEDS_ORGANIZER_CONFIRMATION` | 建议尽早，截止 2027-02-12 前 |
| **C11** | 在 Bilibili 发布软件介绍主片（现行基线：静态背景版 v3，SHA-256 `e41ed54ee7ee4a424cfe3c4b851aa9e69a9e6854bef73dfe96ada92360c78e9e`），标题/简介/标签栏保留 `#嘉立创EDA AI生态热身赛` 并 `@嘉立创 EDA`；取得链接后回填 GitHub 说明并在赛事活动页以**独立视频链接**正式提交 | ✅ **B 站已发布**：https://www.bilibili.com/video/BV17RmMzsEWs/ （BV 号 `BV17RmMzsEWs`，2027-01-02 17:09:21），标题/话题实测一致；GitHub 说明已回填；8 文件 SHA 见 `现行发布基线_SHA登记.md`；赛事活动页独立链接提交仍待完成 | 2027-02-12 |
| **活动页提交** | 在赛事活动页正式提交作品（公开展示与视频链接不替代正式提交） | **尚未提交** | 2027-02-12 |
| **资格自查** | 确认非嘉立创员工、未挂名参赛、已入赛事社群 | 待本人确认 | 2027-02-12 |
| **仓库公开性** | 保持 `mengqy2022/BoardCraft` 在评审期与公示期（含 2027-03-01～03-08）公开可访问 | 仓库已公开；`origin/main=06c9d8f` 已推送、工作区 clean | 评审期全程 |

## 3. 本轮软件侧状态（已完成）

- `cad58ab` 之后的提交均已推送，`origin/main=06c9d8f`；远端干净 clone 714 条 SHA256 0 失配、`tools/selfcheck.py` 8/8 PASS、GitHub Actions `#53084687912` `success`。
- GitHub About / Topics / Releases 由本人在网页端核对，建议 Topics 仅添加与实际功能相符项，不把未实现的 MCP 支持写成已实现，见 [发布准备](github-release-checklist.md)。
