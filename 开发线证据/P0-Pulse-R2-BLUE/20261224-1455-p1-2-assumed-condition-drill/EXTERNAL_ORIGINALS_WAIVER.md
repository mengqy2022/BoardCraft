# 外部责任方原件等待的放弃声明（WAIVED_BY_USER）

**决策来源**：用户 2026-12-24 14:52 明示「我没有办法获得板厂回函」，要求换一种思路；在给出的路线中选择「A 假设工况演练 + B 放弃声明」。
**判定**：`WAIVED_BY_USER` —— 放弃**等待外部责任方原件作为开发线前置**这一验收方法，不是关闭判据、不是放宽门禁。

## 放弃的范围

| 项 | 原归属 | 现在 |
| --- | --- | --- |
| U2 板厂能力原件 + 四字段 `attestation` | SOP 第①步、U2 判据、A1 共用版本源 | 不再作为开发线等待项；**契约中 U2 仍 `blocked`** |
| A1 层叠与材料（Dk/Df/铜厚/阻焊/能力版本号与生效日期） | SOP 第③步阶段 A 第一项 | 不再作为开发线等待项；正式模板 `<REQUIRED_A1_*>` 占位符保持 |
| 依赖上述原件的 SOP 第①步 → 第③步顺序 | 正式回填 8 步 | 开发线不再按此顺序推进；投板/排名线仍按 SOP 不动 |
| 5 槽中其余未签署槽（3/4/5）、C1b、阶段 C 实测/DFM | SOP 第②/⑤/⑥步 | 同样不再作为开发线等待项；均保持 `DEFERRED` 或 `blocked` 原状 |

## 必须说清的四条边界

1. **waive ≠ closed**：`preflight_closure.json` 的 16 项状态一字不改，U2 仍 `blocked`（`inbox/U2/` 仍只有模板）；`preflight.json`、`production_release` / `hardware_tested` / `effective_uf` 一律不动。放弃的是「等」，不是「判据已满足」。
2. **机器门禁一条不放宽**：`validate_sourced_inputs`、`validate_solve_result`、`validate_stage_c_result`、`p1_2_stage_gate`、`replay_all`、证据包清单、`--r2 --require-ready` 退出 2 全部照旧；`ABC_NOT_ADMITTED` 10 项阻断不变。
3. **不代签、不伪造**：不构造 `attestation`、不把公开工艺能力页 / 族级典型曲线 / 设计复算 / 通用参数冒充责任方原件或 A1/A3 来源值；正式 `.sif` 模板 20 个 `<REQUIRED_*>` 占位符保持空值。
4. **后果自担**：投板 / 排名线**永久 `BLOCKED`**，不排名、不计算分差、生产 HOLD 不解除；除非用户明示撤销本 waive 并按 SOP 补齐全部责任方原件。

## 开发线改走什么

- **A 假设工况演练**（本目录 `drill.py`）：在隔离副本用明示标注的通用工程假设 / 数值方法参数，真调本地编译验证的 `ElmerSolver` 跑两档网格，只验证求解链 / 工具链 / 网格可用；结果标 `SYNTHETIC_NOT_PHYSICAL` / `NOT_EVIDENCE`，不产出 BLUE 回流场量、不写回骨架、不调用 `validate_solve_result`、不关任何判据。
- 后续可选方向：基于 A2 已有几何（参考铜缺口 6.747318 mm、最近 GND 缝合过孔 74 mil、5 段 14.142438 mm）做不依赖外部原件的纯几何 / 拓扑回流路径可达性分析；或继续做归档复核、门禁反例、文档提交推送等离线收尾。

## 撤销条件

用户在新会话中明示撤销本声明，并按 `20261223-2315-p1-2-formal-backfill-sop/README.md` 补齐 5 槽责任方原件与 attestation、A1/A3 来源值、A3-4 容差确认、阶段 C 实测/DFM 后，才恢复按 SOP 顺序推进投板/排名线。本声明不自动恢复、不自动解除 HOLD。

**状态不变**：开发线 `READY_FOR_OFFLINE_DEVELOPMENT`、投板线 `BLOCKED`、生产 HOLD、不排名、分差 null、`--require-ready` 退出 2、未提交未推送。
