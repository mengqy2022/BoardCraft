# Git 状态报告（Phase 0/1 基线）

| 项目 | 值 |
| --- | --- |
| 工作目录 | `D:\workplace\workplace_Embedded\contest\BoardCraft` |
| HEAD Commit | `83392f16e416930889f4eef5dca536a17ce824ca` |
| 当前分支 | `main` |
| 远端 | `origin	https://github.com/mengqy2022/BoardCraft.git (fetch)<br>origin	https://github.com/mengqy2022/BoardCraft.git (push)` |
| 提交数 | 101 |
| origin/main...HEAD (behind/ahead) | `0	0` |
| Git LFS | git-lfs/3.3.0 (GitHub; windows amd64; go 1.19.3; git 77deabdf)；当前跟踪 0 个 LFS 对象 |
| 独立备份 | `E:\Temp\BoardCraft-Phase0-Backup-20261230-110641\BoardCraft` |

## 未提交改动分类（保护对象，禁止覆盖）

| 状态码 | 数量 | 说明 |
| --- | ---: | --- |
| ` D` | 245 | 已删除（工作区） |
| ` M` | 13 | 已修改（工作区） |
| `??` | 1 | 未跟踪新增 |

## 与 HEAD 的差异明细（非删除项 + 删除项统计）

- ` M CHANGELOG.md`
- ` M README.md`
- ` M README_EN.md`
- ` M SKILL.md`
- ` M docs/ROADMAP.md`
- ` M docs/离线测试案例.md`
- ` M docs/评审指南.md`
- ` M docs/质检与触发边界.md`
- ` M docs/赛事/目标验收表.md`
- ` M examples/清理候选清单.json`
- ` M tests/test_boardcraft_live.py`
- ` M tools/README.md`
- ` M tools/boardcraft.py`
- `?? docs/能力边界与功能状态.md`

- 已删除文件共 245 个：完整清单见 `git -C contest/BoardCraft status --porcelain -uall`，均已完整保存在 Phase 0 备份中。

## 风险发现

1. 当前 workspace `core.autocrlf=true`；在备份副本中重新触发 git 状态检查时，有 4 个原工作区视为干净的文件（`references/task-routing.md`、`review/data.js`、`review/lab.html`、`review/transfer.css`）显示 ` M`，但字节 SHA256 与原工作区完全一致。这是 index stat 缓存失效后的行尾归一化漂移，**不是内容改动**；提交前须确认这些文件的行尾口径，避免把无关 EOL 改动混入提交。
2. 现有 245 个未提交删除属于 2026-12-30 早前的瘦身操作；按任务书 §2.2/§2.4，本轮 Phase 0/1 已完整备份并原样保护，**未追加任何删除**，待用户按 Phase 3 明确确认后再处置。
