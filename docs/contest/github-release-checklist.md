# GitHub 发布准备检查（Phase 11）

> **口径时点**：2027-01-01（`HEAD=cad58ab`）。区分「仓内可核验」与「网页端本人操作」；未核对的一律标 `NOT_VERIFIED`，不写成通过。

| 检查项 | 当前状态 | 证据 / 操作 |
|---|---|---|
| README | 仓内已核验 | [README.md](../../README.md) 中文首页三代表案例、7 条核心能力、技术架构、Skill 接入；[README_EN.md](../../README_EN.md) 同步 |
| About 描述 | `NOT_VERIFIED`（网页端） | 建议如实写「AI hardware engineering review and design assistant for JLC EDA, with rule-driven analysis, reproducible evidence and multi-agent compatibility.」；由本人在 GitHub 设置页核对 |
| Topics | `NOT_VERIFIED`（网页端） | 候选 `boardcraft` / `jlc-eda` / `ai-agent` / `hardware-design` / `pcb-design` / `schematic` / `agent-skill` / `eda-automation` / `electronics`；**仅添加与实际功能相符项，不添加 `mcp`**（未实现 MCP 支持） |
| LICENSE | 仓内已核验 | [LICENSE.txt](../../LICENSE.txt) CC BY-SA 4.0；目录级许可边界见 [SOURCES.md](../SOURCES.md) |
| Releases | `NOT_VERIFIED`（网页端） | 可创建 `v1.0.0` 对应 `boardcraft-contest v1.0.0`，发布前先完成 `cad58ab` 推送；历史对照组归入扩展案例/独立 Release，不删除原始历史记录 |
| 视频链接 | 待 C11 | MP4 属本地归档，不进公开仓；待本人上传 Bilibili 后回填 [README.md](../../README.md) 与 [视频说明](../视频/视频说明.md)，并按赛事页独立视频链接字段正式提交；见 [视频提交清单](video-submission-checklist.md) |
| 安装方法 | 仓内已核验 | [installation.md](../installation.md)、[SKILL.md](../../SKILL.md)「依赖与多宿主安装」 |
| 测试命令 | 仓内已核验 | [README.md](../../README.md) 第 9 节、[acceptance-criteria.md](acceptance-criteria.md) 第 2 节 |
| 示例工程 | 仓内已核验 | 7 个原生 EDA 主工程仍在 `examples/`；三代表案例见 `examples/B_STM32_MinSys/README.md`、`examples/D_0_20mA/README.md`、`examples/F_Pulse_R2/README.md` |
| 赛事标签 | 仓内已核验 | README 顶部与视频说明保留 `#嘉立创EDA AI生态热身赛` |
| 版本号 | 仓内已核验 | `boardcraft-contest v1.0.0`（[provenance.json](../../provenance.json)）；上游底座 `boardcraft v3.0.2` 分层标注 |
| CHANGELOG | 仓内已核验 | [CHANGELOG.md](../../CHANGELOG.md) 按时间追加整改与检查点记录，不改写历史 |
