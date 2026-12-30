# 第一份审计报告（Phase 0 + Phase 1）

- 执行时间：2026-12-30 11:11:08
- 依据：`D:/OneDrive/BoardCraft-v2.md` §2、§3、§15
- 基线：HEAD `83392f16e416930889f4eef5dca536a17ce824ca`，分支 `main`，提交数 101；工作区未提交 259 项已完整备份至 `E:\Temp\BoardCraft-Phase0-Backup-20261230-110641\BoardCraft`。

## 1. 体积与文件统计

| 指标 | 数值 |
| --- | ---: |
| 工作区受控文件（不含 .git） | 2534 |
| 目录数（不含 .git 内部） | 444 |
| 工作区总体积（不含 .git） | 358.80 MB |
| `.git` 体积 | 207.29 MB |
| 含 .git 总占用 | 566.08 MB |
| 精确重复文件组 / 可省体积 | 133 / 43.50 MB |
| Git 状态 IGNORED | 194 |
| Git 状态 TRACKED | 2327 |
| Git 状态 UNTRACKED | 13 |

## 2. 顶层目录体积

| 顶层 | 文件数 | 体积 | 占比 |
| --- | ---: | ---: | ---: |
| examples | 1378 | 243.12 MB | 67.76% |
| 开发线证据 | 845 | 89.01 MB | 24.81% |
| assets | 12 | 12.68 MB | 3.54% |
| evidence | 64 | 3.60 MB | 1.00% |
| review | 29 | 3.52 MB | 0.98% |
| tests | 33 | 3.41 MB | 0.95% |
| docs | 30 | 1.62 MB | 0.45% |
| tools | 48 | 511.98 KB | 0.14% |
| repro_codex | 35 | 477.72 KB | 0.13% |
| 赛事交付包 | 6 | 414.01 KB | 0.11% |
| (root) | 8 | 205.93 KB | 0.06% |
| references | 19 | 70.34 KB | 0.02% |
| handoff | 13 | 63.09 KB | 0.02% |
| profiles | 8 | 49.50 KB | 0.01% |
| scripts | 4 | 35.18 KB | 0.01% |
| LICENSES | 1 | 33.86 KB | 0.01% |
| .github | 1 | 2.66 KB | 0.00% |

## 3. 分类分布（A–L）

| 分类 | 名称 | 文件数 | 体积 |
| --- | --- | ---: | ---: |
| A | CORE_SOURCE | 51 | 545.08 KB |
| B | CORE_CONFIG | 28 | 1.59 MB |
| C | AGENT_SKILL | 34 | 287.31 KB |
| D | REQUIRED_TEST | 33 | 3.41 MB |
| E | ACCEPTANCE_EVIDENCE | 62 | 6.56 MB |
| F | REPRESENTATIVE_EXAMPLE | 531 | 127.90 MB |
| G | HISTORICAL_EVIDENCE | 1586 | 185.76 MB |
| H | DEMO_ASSET | 10 | 9.73 MB |
| I | GENERATED_ARTIFACT | 162 | 22.51 MB |
| K | THIRD_PARTY_ASSET | 36 | 511.58 KB |
| L | UNKNOWN_REVIEW | 1 | 9.90 KB |

## 4. 关键发现与风险

1. 仓库当前 566.08 MB（含 .git），其中 `开发线证据/` 为开发线逐字节归档（SHA 绑定，不可删改），`assets/` 含演示视频，`.git` 占 207.29 MB。
2. 未提交改动 245 D + 13 M + 1 ?? 为 2026-12-30 早前整改结果，已完整备份并原样保护；按 §2.2 严禁覆盖，本轮未做任何新增删除。
3. 检测到 4 个 EOL stat 缓存漂移文件（字节一致），提交前需核对行尾，避免无关改动混入。
4. 精确重复文件 133 组；路径引用统计与可疑断链见 `dependency-map.md`（需区分模板/外部路径与真实断链）。
5. Git LFS 未使用；按 §4.4 本轮不重写历史，若需历史瘦身须单独提出方案获批。

## 5. 审计产出文件

- `docs/audit/inventory.csv`
- `docs/audit/directory-size-report.md`
- `docs/audit/large-files-report.md`
- `docs/audit/duplicate-files-report.md`
- `docs/audit/file-classification.csv`
- `docs/audit/dependency-map.md`
- `docs/audit/cleanup-recommendations.md`
- `docs/audit/git-status-report.md`
- `docs/audit/sha256-manifest.txt`
- `docs/audit/phase0-environment-backup.md`
- `docs/audit/phase1-audit-report.md`

## 6. 未解决问题与下一步

- REVIEW_REQUIRED：分类 L（UNKNOWN_REVIEW）的 1 个文件、重复文件 133 组、既有 245 项未提交删除，已在 Phase 2 逐项核对代码/README/测试/Git 历史引用并形成 `docs/audit/phase2-slimming-plan.md`。
- Phase 2 只输出分类定稿与瘦身方案；**Phase 3 文件清理必须获得用户明确确认后才执行**。
