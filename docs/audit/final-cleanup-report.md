# 最终清理与瘦身报告

> **口径时点**：2027-01-01（`cad58ab` 与 `16515ab` 已推送，本地与远端一致）。本文由 [Phase 2 瘦身方案](phase2-slimming-plan.md)、[Phase 3 报告](phase3-report.md)、[LOCAL_ARCHIVE](LOCAL_ARCHIVE.md) 与 `docs/audit/` 基线报表重编；**所有移出文件均保留原相对路径镜像，零删除**。

## 1. 清理前后体积对比

| 阶段 | 文件数 | 工作区体积 | 说明 |
|---|---:|---:|---|
| Phase 0 基线（整改前） | 2534 | 358.79 MB | 含中间产物、重复 ZIP、原始资料包与历史证据 |
| Phase 2 第一轮清理后（含 `.git`） | — | 659 → 570 MB | 删除 245 个未引用中间产物 + 81.4 MB 可重建 ZIP |
| Phase 3 公开仓代码源化后 | 759 | 42.17 MB | 2185 个非代码源文件移出至本地归档，GitHub 只留代码源 + 三核心案例 EDA 主工程 + 410 个结构化 JSON |
| 当前已推送检查点（含评审软件回放帧与 GIF 完整恢复） | 946 | 154.79 MB | Git 已跟踪文件口径（排除两份清单自身）；按 manifest.json sha256 恢复 178 张回放帧 PNG + 24 个 GIF（0 失配），review_v1.2 扩展为全部 7 案例三模式并同步至公开仓 review/ |

> `.git` 历史约 207 MB **未重写**，102 次连续提交完整保留；公开仓体积口径与含 `.git` 的整仓体积口径不同，比较时不可混用。

## 2. 处置方式与零删除原则

| 类别 | 处置 | 归档位置 |
|---|---|---|
| 245 个未引用中间产物、81.4 MB 可重建 ZIP | 删除（可从历史与原始资料重建） | git 历史 `83392f1` 及之前 |
| 2185 个非代码源文件 | **移出而非删除**，原相对路径镜像 | `E:\BoardCraft-Local-Evidence-20261230\`（316.64 MB / 1775 文件） |
| 演示 MP4、GIF、原题包、开发线证据、赛事交付包 | 移出公开仓，本地归档 | `E:\BoardCraft-Local-Evidence-20261230\` |
| E2E 试验副本 | 移出公开仓，本地归档 | `E:\BoardCraft-Local-Evidence-20261230\model-compatibility-trials\` |
| 本轮 P0/P1 修改前原件 | 逐轮备份 | `E:\Temp\BoardCraft-P0-fix-backup-20261230-1508\`、`E:\Temp\BoardCraft-P1-1-2-backup-20261230-1630\` |

## 3. 完整性验证

- 移出文件可按原相对路径回仓，恢复后 `tools/selfcheck.py --full` 可复验 298/298 + 14/14。
- 瘦身未改写 git 历史，`.gitattributes` 与 LF 行尾保持；EOL 漂移 4 文件在提交时用 `:(exclude)` 排除，远端干净 clone 均为 LF。
- 公开仓链接校验同时覆盖仓内相对链接与外部 `raw.githubusercontent.com/mengqy2022/BoardCraft/main/` 路径，死链 0（Phase 3 曾漏检 3 处已归档 MP4 外链，已于 P0-1 修复）。
- 最终文件清单与 SHA256 见 [final-file-list.txt](final-file-list.txt) 与 [sha256-manifest-final.txt](sha256-manifest-final.txt)；`tools/generate_final_manifest.py` 以 `git ls-files -z` 已跟踪文件为唯一范围（排除两份清单自身），避免把 127 个 `.gitignore` 忽略文件混入清单。`.gitattributes` 顶部 `* text=auto eol=lf` 强制任意平台 checkout 为 LF，后续 `-text`/`binary` 例外保持原始证据字节；已消除 90 处工作区行尾漂移。
- 远端干净 clone 复验：`python -B tools/selfcheck.py`（8/8 PASS）+ `sha256sum -c docs/audit/sha256-manifest-final.txt`（713 条零失配）；清单可运行 `python -B tools/generate_final_manifest.py` 重复生成比对。

## 4. 清理边界

本次仅整理 `contest/BoardCraft` 内层公开仓；上层工作区 `HANDOFF.md`、日志与原始资料目录 `references/originals/` 保持原样，未删除任何供应商资料或历史索引。
