# 开发线离线证据归档（P0-Pulse-R2-BLUE）

本目录是把工作区根 `runs/P0-Pulse-R2-BLUE/` 下本系列 8 个开发线证据目录按字节原样归档到本仓库的副本，共 42 个文件（约 1.2 MB），逐文件 SHA-256 与源目录一致。目的是让这些交付物随 `BoardCraft` 仓库一起推送与交接，不随本地 `runs/` 留在单机。

## 目录清单

| 目录 | 内容 | 自检 |
| --- | --- | --- |
| `20261224-2310-p1-2-a2-topology-reachability/` | A2 拓扑可达性与直接投影覆盖 | 见各目录 `README.md`、`*_probes.json` |
| `20261225-0845-p1-2-a2-gap-intervals/` | 缺口区间与同参考层连续缺口链 | 同上 |
| `20261225-0910-p1-2-stitching-sensitivity/` | 假设性 GND 缝合过孔位置纯几何敏感性 | 30/30 |
| `20261225-1042-p1-2-candidate-distance-ranking/` | 192 候选点按换层点距离排序与最近 3 标注 | 28/28 |
| `20261225-1120-p1-2-a2-return-geometry-diagnosis/` | A2 回流几何诊断汇总与薄弱环节清单 | 29/29（一致性 14/14） |
| `20261225-1300-p1-2-a2-candidate-placement-feasibility/` | 候选点放置可行性静态几何细化 | 27/27 |
| `20261226-1010-fab-capability-dfm-rules/` | 通用板厂工艺能力 DFM 规则表与只读预检器 | 22/22 |
| `20261226-1440-p1-1-u2-formal-change-request/` | U2 正式变更说明（已按方案 A 生效） | — |

## 复放口径（重要）

- 这些脚本的 `BINDINGS` 使用工作区根绝对路径（`D:/workplace/workplace_Embedded/runs/P0-Pulse-R2-BLUE/...`），因此**本目录是字节级归档副本，不是改路径即可独立复放的镜像**。要复放请回到原工作区根 `runs/P0-Pulse-R2-BLUE/` 执行，或先把 `BINDINGS` 与上游依赖一并迁到新位置。
- 证据清单 `evidence_pack_manifest.py` 自动递归发现 `contest/BoardCraft/evidence/`，本目录 43 个文件已纳入清单（474 → **517 份**），`verify_evidence_pack.py` 复验 **517/517 SHA 一致、零漂移**；既有绑定与门禁口径不变。

## 边界

全部为只读离线几何/规则分析，**不写回 PCB、不重铺铜、不跑 EDA/DRC、不证明回流、不含投板前实物测试**。软件侧 DFM 判定为 `DFM_FAB_CAPABILITY_RULES_PASS`（「规则通过即通过」的暂时规定）；项目投板放行契约另行管理，U2 `blocked`、生产 HOLD、`--require-ready` 退出 2 均不变。详细结论见各目录 `README.md` 与 `verdict.json`，以及仓库 `CHANGELOG.md` / `docs/ROADMAP.md`。
