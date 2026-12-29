# P0-Pulse-R2-BLUE · P0.1 可靠性修复 + P0.2 完整 EDA 验收

2026-12-22 · WorkBuddy 执行，回交 Codex 独立复核。原始工程只读；`A_original/` 与 `B_c26/` 为仓库外独立副本。

![BLUE 优化前后差异](blue_diff_c26.svg)

## 结论

候选 **26**（U2.30→R8.1，BLUE，5 段、2 孔）把该网从 **14.320985 mm 缩短到 14.142438 mm**（−0.178547 mm / 1.25%），**最小异网间距保持 9.217 mil**，过孔数不增，其他 194 条走线与 46 个过孔逐项不变。两侧均完成真实 CLI 首检、泪滴重建、重铺、保存关闭、headless 重开、终检与 Gerber 特征一致性检查；状态 `ready_for_review`，**不放行生产**。

## P0.1 可靠性修复

- 合入 Codex `proposed-format-fix.patch`：删除记录整条省略、补齐末条终止符；补丁输出与 Codex 实际检查副本逐字节一致（sha `eaeb2167…`），原生格式校验 0 error / 0 warning。
- 新增 `tools/eda_cli.py`：`format validate` 强制门禁 + `open --headless true` 冷启动 + invoke/session 封装；检查顶层 `ok` **与** `value.ok` / `summary.error`，避免"进程成功但业务失败"漏报。
- 修复 `tools/blue_route_candidate.py`：圆形线端、按真实边距计算间距、按邻网不退化优先筛选、同网过孔孔口不得压焊盘。移除原"38 个改进候选长度完全相同"的错误表述。
- 原候选 0（13.785342 mm）因最小间距 9.217→8.456 mil 被拒绝；修复后 56 个安全候选，其中 10 个短于基线。

## P0.2 完整 EDA 验收

| 项目 | A 原版副本 | B 候选 26 |
|---|---:|---:|
| 原生格式门禁 | 0 error / 0 warning | 0 error / 0 warning |
| 首次 DRC / 飞线 | 0 / 0 | 0 / 0 |
| 底层走线 / 过孔 / 铺铜 | 27 / 48 / 2 | 26 / 48 / 2 |
| 重开终检 DRC / 飞线 | 0 / 0 | 0 / 0 |
| 原理图 / PCB 逐脚 | 140 / 140 一致 | 140 / 140 一致 |
| BLUE 泪滴 | 4（原样） | 5（重建） |
| Gerber 端点覆盖 | 1.0 | 1.0 |
| 回流网格（6/4 mil） | 5 路径稳定 | 5 路径稳定，A/B 差异 ≤0.011% |

## 证据入口

- 回交结果：`result.json`
- 前后工程：`A_original/`、`B_c26/`；差异图 `blue_diff_c26.svg`
- 候选清单 / 入选方案：`candidates_r2.json`、`selected_c26.json`、`frozen_diff.json`
- CLI 首检 / 终检：`first_pass_A.json`、`first_pass_B.json`、`final_B_presave.json`、`reopen_A.json`、`reopen_B.json`
- Gerber：`A-bottom.GBL`、`B-bottom.GBL`、`gerber_consistency_A.json`、`gerber_consistency_B.json`
- 回流与质量：`electrical_A/`、`electrical_B/`、`quality_compare/`
- 门槛：`V07_V08_V09_核验.json`

## 未关闭

V07 装配工具净空与物料依据、V09 的 PI/SI/EMC/thermal/FAB 未闭合；制造条件未共享，不计算分差或排名。全部工程保持生产 HOLD，交回 Codex 独立复核。
