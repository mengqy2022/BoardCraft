# 赛事合规报告

> **口径时点**：2027-01-01（本地 `HEAD=cad58ab`，远端 `origin/main=ecb61df`）。由 [contest-rules-mapping.md](contest-rules-mapping.md)、[eligibility-review.md](eligibility-review.md)、[submission-checklist.md](submission-checklist.md)、[目标验收表](../赛事/目标验收表.md) 与 [参赛标的与合规声明](../赛事/参赛标的与合规声明.md) 重编。
> **规则依据**：[官方规则原件与条款摘录](official-rules-archive.md)。待主办方书面解释项标 `NEEDS_ORGANIZER_CONFIRMATION`，不推测官方口径。

## 1. 13 条核对项结论

| # | 核对项 | 结论 |
|---|---|---|
| 1 | 赛道选择 | 已提交 AI Agent 赛道 |
| 2 | 新立项要求 | `NEEDS_ORGANIZER_CONFIRMATION`（立项 2026-12-11、内容最早 12-08 均在窗口内；底座 v3.0.2 如实披露为依赖，C10 定稿待发送） |
| 3 | GitHub 公开仓库 | 仓库已公开且历史连续；`cad58ab` 本地已提交，推送因网络阻塞待执行 |
| 4 | 中文 README | 已满足，含三代表案例、7 条能力、架构、Skill 接入与许可边界 |
| 5 | 目标验收表 | 已满足（G-00～G-19），G-10 已诚实降级 |
| 6 | 连续 Commit / PR | 已满足，无历史重写 |
| 7 | 至少三个可运行测试案例 | 已满足（10/1/4 + 223/223 + selfcheck 8/8） |
| 8 | 演示视频 | 主片已生成核验，**发布待本人完成（C11）** |
| 9 | 赛事话题 | 已满足，README 与视频说明一致 |
| 10 | 模型接入 | 宿主级已实证（非插件 / Agent 层 / CLI 驱动） |
| 11 | 多模型兼容性 | 宿主级 3/3 PASS；腾讯 `hy4.1-flash` 模型级 3/3 PASS（宿主自证），其余 `NOT_TESTED` |
| 12 | 第三方许可 | 已满足（CC BY-SA 4.0、C 例 GPL 目录级边界、D/E 原题包不分发） |
| 13 | 原创性和来源披露 | 已满足，含完整四列新旧功能差异表 |

## 2. 赛事风险清单

1. **规则 02-1 认定风险（高）**：C10 定稿函未外发，主办方尚未书面确认「前期自有 Skill 作依赖 + 窗口内新立项」口径。缓解：本人发送并归档答复，日期分层不改写。
2. **提交有效性风险（高）**：C11 视频独立链接发布与活动页正式提交均未执行，截止 **2027-02-12**。缓解：本人按 [视频提交清单](video-submission-checklist.md) 与 [提交清单](submission-checklist.md) 完成；公开展示不替代正式提交。
3. **远端可见性风险（已解除）**：`cad58ab` 及后续修复/CI 提交已全部推送，远端与本地一致，干净 clone 713 条 SHA256 零失配、Actions 八项自检全绿。
4. **模型字段口径风险（已分层说明）**：报名表单「模型厂商」字段混写厂商/声称模型/Agent 产品，历史轮次与 OpenAI/Codex 保持 `NOT_TESTED`；腾讯 `hy4.1-flash` 在宿主注入标识下模型级 3/3 PASS（宿主自证、非第三方盲测），身份来源与局限见 `model_identity_attestation`、G-10 与 `provenance.json`。
5. **许可边界风险（中）**：C 例 GPL 3.0 目录级边界、D/E 原题包不分发。缓解：严格按 [SOURCES.md](../SOURCES.md) 与 [来源与归属](originality-and-provenance.md) 执行。
6. **网页发布核对风险（低）**：About / Topics / Releases 未核对；不得把未实现的 MCP 支持写成已实现。

## 3. 不得越界的口径

- 不把「报名审核中」写成「资格已通过」，不把「宿主级 PASS」写成「模型级 PASS」。
- 不把离线回放/复算写成在线 EDA DRC，不把设计检查写成制造放行或实物验证。
- 不把 2026-11-01/11-19 的底座发布时间改写为立项日，不把继承内容宣称为本次新增。

详细逐项映射见 [contest-rules-mapping.md](contest-rules-mapping.md)，最终验收判据见 [acceptance-criteria.md](acceptance-criteria.md)。
