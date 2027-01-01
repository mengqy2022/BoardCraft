# integration 层（契约分类）

本目录不复制或移动测试文件；`tests/classification.json` 是唯一分类事实源。

**判据**：跨多模块协作、回放结构化证据或几何/电气模型复算；公开仓可执行部分与依赖本地归档部分分开标注。

| 分组 | 文件 | 用例数 | 公开仓状态 |
|---|---|---:|---|
| 公开仓可执行（7 个 / 101 项） | `../test_boardcraft_live.py`、`../test_blue_route_apply.py`、`../test_blue_route_candidate.py`、`../test_contest_audit.py`、`../test_electrical.py`、`../test_quality.py`、`../test_schematic_drc_evidence.py` | 18 / 2 / 10 / 17 / 25 / 25 / 4 | PASS |
| 依赖本地归档（7 个 / 75 项） | `../test_b_electrical.py`、`../test_b_revision.py`、`../test_project_gate.py`、`../test_pulse_lab.py`、`../test_pulse_r2.py`、`../test_single_page_gate.py`、`../test_transfer.py` | 15 / 12 / 11 / 8 / 10 / 7 / 12 | `NOT_EXECUTED`（归档恢复后 298/298 基线） |

**集成检查（Phase 3 前 14 条主检查口径）**：公开仓 6 条 PASS（`boardcraft.py check --coverage`、`check --list --mechanical`、`pulse_preflight.py --check`、`--r2 --check`、`transfer.py --check`、`electrical.py --check`），另 8 条因依赖本地归档标 `NOT_EXECUTED`，逐条命令见 [classification.json](../classification.json)。

**离线/在线边界**：以上测试均只回放已保存证据或做静态模型复算，**不是本次在线 EDA DRC**；在线执行归 [agent_e2e](../agent_e2e/README.md)。
