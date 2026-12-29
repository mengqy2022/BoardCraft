# U2 门禁反例：为什么 U2 一直 blocked

**时点**：2026-12-24 23:20（GMT+8）
**性质**：只读反例探针。真实工作区一字未改；全部变异在临时目录契约副本上执行，调用真实的 `check_preflight_closure.py` 与 `pulse_preflight.py --r2 --require-ready`。
**结论**：`PASS`（2/2 基线 + 11/11 拒绝/状态不变 + 2/2 形式边界披露），`U2` 仍 `blocked`，`--require-ready` 退出 2，生产 HOLD 未破。

## 1. U2 判据是什么

来自 `runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json`：

| 字段 | 值 |
| --- | --- |
| `id` | `U2` |
| `criterion` | 确认电镀后成品槽宽与 0.50 mm 钻刀 / 0.70 mm 刀程的关系 |
| `evidence_type` | `supplier_confirmation`（4 类高信任之一） |
| `owner` | PCB 板厂 / 连接器供应商 |
| `status` | `blocked`，`evidence: []` |
| `acceptance_test` | 板厂书面成品槽宽公差 + 连接器厂家插合配合尺寸，二者可比；留原件与 SHA-256 |
| `remaining` | 需板厂成品槽宽公差与厂家配合尺寸，二者都缺。 |

契约顶层 `attestation_required_for_high_trust_closed: true`；`check_preflight_closure.py` 对 `closed + high_trust` 的硬判据是：

1. `evidence` 非空；
2. 至少一条证据带 `attestation` 且含 `signer` / `date` / `original_sha256` 三字段；
3. 本地证据 `path` + `sha256` 必须命中工作区中真实存在且字节一致的文件（按 `BASES=(WORKSPACE, BOARDCRAFT)` 解析）；
4. `remaining` 以「无」开头；
5. 联动一致：`status_counts`、`criteria_count`、`gate_contract.expected_exit_now`、`external_inputs_required` 覆盖所有未 closed 项、无 `FORBIDDEN_CLAIMS`、未闭合时 `production_release=false` 且 `hardware_tested=false`。

**U2 是双主体比对判据**：板厂镀后成品槽宽公差 + 连接器厂家插合配合尺寸，二者可比。单方文件即使真实，也不构成判据闭环。

## 2. 为什么一直 blocked（当前缺口）

- `inbox/U2/` 只有 `attestation.template.json`，**无原件、无 `attestation.json`**；`batch1_result.json` 对 U2 的 dry-run 结论是 `can_close=false`，原因 `inbox/U2/attestation.json missing`（对照：U1 有 HRO 原件 PDF + 四字段 attestation，SHA 自洽，已 `closed`）。
- 2026-12-24 14:52 用户明示「我没有办法获得板厂回函」，选择 A+B（假设工况演练 + `WAIVED_BY_USER` 放弃等待）。`EXTERNAL_ORIGINALS_WAIVER.md` 第 1/3 条写明：**waive ≠ closed**，不构造 attestation、不把通用参数冒充原件，契约 U2 仍 `blocked`，投板/排名线 `BLOCKED`。

### 近期已做工作为何均不能关闭 U2

| 产物 | 为何不能替代 |
| --- | --- |
| `20261224-1250-cam-060-reexport/verdict.json` | 设计侧一键导出与槽刀 `0.50→0.60` / 刀程 `0.70→0.60` 复核，证明设计意图；不含板厂镀后公差与双主体比对 |
| `20261224-1455-p1-2-assumed-condition-drill/typical_parameters.json` | 显式工程假设演练输入，`SYNTHETIC_NOT_PHYSICAL`，不得充当责任方原件 |
| `20261224-1455-p1-2-assumed-condition-drill/EXTERNAL_ORIGINALS_WAIVER.md` | 放弃等待的声明，非判据满足证明 |
| `20261224-2310-p1-2-a2-topology-reachability/topology_reachability.json` | BLUE 几何/拓扑可达性分析，`NOT_RETURN_PROOF`，与 USB-C 槽宽正交 |
| `20261222-2335-replay-pack` 方案③ `OPTION_3_ACCEPT_MACHINE_GATE` | 仅替代组织意义独立复核，不替代责任方原件 |

## 3. 反例矩阵（脚本：`u2_gate_counterexamples.py`）

| 探针 | 类别 | 门禁响应 | 说明 |
| --- | --- | --- | --- |
| C0_real_contract_baseline | control | gate exit 0；U2 blocked；`--require-ready` 2 | 真实基线 7/1/8 |
| C1_inbox_u2_absence | control | U2 槽仅模板；`can_close=false`；U1 原件 SHA 自洽 | 收件槽现状与合法路径对照 |
| A1_u2_closed_empty_evidence | reject | `closed without any evidence` + 高信任缺 attestation | 空口关闭 |
| A2_u2_closed_with_verdict | reject | 高信任缺 attestation（**无** SHA mismatch） | CAM 0.60 真实文件 SHA 命中仍不够 |
| A3_u2_closed_with_typical_parameters | reject | 同上 | 假设典型参数不能当原件 |
| A4_u2_closed_with_external_originals_waiver | reject | 同上 | waive ≠ closed |
| A5_u2_closed_with_topology_reachability | reject | 同上 | 拓扑分析不能当原件 |
| A6_u2_blocked_plus_cam060_evidence | no_state_change | gate exit 0，U2 仍 `blocked` | 追加设计侧证据不改变判据状态 |
| A7_u2_closed_with_unfilled_template_attestation | reject | `neither local path nor external url` | 空模板不是签署 |
| A8_u2_closed_with_fabricated_missing_original | reject | `missing or SHA mismatch (stale)` | 编造原件名与 SHA 被 SHA 绑定挡住 |
| B1_u2_closed_with_self_signed_design_artifact | boundary_disclosure | 契约门禁形式 PASS；`--require-ready` 仍 2 | **形式边界**：不验 signer 身份/原件来源；属代签伪造，禁止 |
| B2_u2_evidence_type_downgraded_to_design_recheck | boundary_disclosure | 契约门禁形式 PASS；`--require-ready` 仍 2 | **形式边界**：不锁定判据原始类型；属篡改，禁止 |
| C1_u2_closed_without_counts_recompute | reject | `status_counts disagrees` | 汇总一致性 |
| C2_u2_closed_without_exit_expectation_recompute | reject | 高信任缺 attestation；`expected_exit_now` 仍须 2 | 单项变化不改退出码契约 |
| C3_u2_blocked_with_attestation | reject | `blocked but carries an attestation` | 禁止「挂 blocked 预置签署」 |
| C4_u2_forbidden_claim_in_contract | reject | `forbidden claim present` | 禁止文本暗示「供应商已确认」 |

## 4. 门禁形式边界（必须如实披露）

B1/B2 证明 `check_preflight_closure.py` 是**形式门禁**：它验证 attestation 三字段齐备与原件 SHA 命中，但**不核验 signer 是否确为 PCB 板厂/连接器供应商、不核验原件是否来自外部责任方、不锁定每项判据的 `evidence_type`**。因此：

- 若有人自签 attestation 或把 U2 降级为 `design_recheck`，契约门禁可形式上通过；这属于**代签/伪造/篡改判据**，违反 `gate_contract.forbidden_shortcuts`、`EXTERNAL_ORIGINALS_WAIVER.md` 第 3 条与 `apply_batch1.py` 的原件验真语义，**不是合法关闭**；
- 即便如此，`pulse_preflight.py --r2 --require-ready` 仍退出 2（真实 `preflight.json` 的 `production_release=false` 未被提交人改写）；而改写生产字段属越权，会被 `replay_all.py` 的 `fake_production_release` 与 `probe_negative.py` 的 `hold_violation` 拦截；
- 开发线要求生产 HOLD 完整，任何绕过尝试都会使 `p1_readiness.py` 判 `BLOCKED_DEVELOPMENT`。

## 5. 合法关闭 U2 的唯一路径

1. 板厂就 `runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/requests/U2_pcb_fab_confirmation.md` 书面回传镀后成品槽宽公差与检验口径（含 0.60 mm 钻刀 / 0.60 mm 刀程、X 向 0.20 mm 环宽）；
2. 与连接器厂家 HRO 原厂图纸 `4×0.60 / 4×1.20` 插合配合尺寸做双向可比比对；
3. 将责任方原件放入 `inbox/U2/`，按 `inbox/ATTESTATION_GUIDE.md` 填 `attestation.json` 四字段（原件 SHA-256 实测）；
4. `apply_batch1.py` dry-run → 人工确认 → `--apply`，自动验原件 SHA、回填契约并重放 `check_preflight_closure.py`；
5. 再连同其余 9 项非 closed 判据、共同制造条件、材料授权澄清与 P1-2 A/B/C 一起，才可能进入投板/排名线讨论。

**当前状态不变**：开发线 `READY_FOR_OFFLINE_DEVELOPMENT`、投板/排名线 `BLOCKED`、U2 `blocked`、生产 HOLD、不排名、分差 null、`--require-ready` 退出 2、未提交未推送。
