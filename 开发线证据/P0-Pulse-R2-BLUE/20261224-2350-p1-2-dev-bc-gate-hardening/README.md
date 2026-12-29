# P1-2 开发线 · 阶段 B/C 门禁硬化与通用参数冒充反例

**判定**：`DEV_BC_GATE_HARDENING_PROBES_PASS_NOT_EVIDENCE`，探针 **20/20 PASS**。
**口径**：跳过板厂内容，继续开发线离线工具硬化；不改任何冻结真源、不代签、不产出场量、不放宽生产门禁。

## 复放

```bash
python -B "D:/workplace/workplace_Embedded/runs/P0-Pulse-R2-BLUE/20261224-2350-p1-2-dev-bc-gate-hardening/bc_gate_hardening.py"
```

只读加载真实 `stage_b_runner.py`、`a3_b_skeleton.py`、`stage_c_plan.py`、`a3_4_lock.json` 与上一轮 `typical_parameters.json` / `dev_sif_parameter_map.json` / `dev_sif_comparison.json`；所有变异在隔离临时目录执行。

## 老雷判定：缺口在哪

| 层 | 现状 | 结论 |
| --- | --- | --- |
| 主入口 `stage_b_runner.validate_sourced_inputs(allow_synthetic=False)` | 拒绝 20 项通用参数冒充（25 项错误） | **已堵住**，正式执行 `--run` 还需 `owner_confirmed=true` |
| 下游 `a3_b_skeleton.validate_solve_result` | 只验 64 位 hex + 非空字符串 + 两档范数差 | **形式缺口 D1**：A1/A3 SHA、solver 版本、10% 容差、`.sif` 输入 SHA 未与冻结锁/来源文件绑定；演练标记未拦截；可形式上 `ok=True` |
| 阶段 C `stage_c_plan.validate_stage_c_result` | 验原件 SHA 与 attestation 字段 | **形式缺口 D2**：禁用来源清单不含 `elmer_simulation`，且 `no_simulation_as_measurement=true` 未与 `source_of_truth`、原始文件路径交叉校验；自签 SHA 对齐后 `.vtu` 可形式上 `ok=True` |

## 本轮新增（只增不减，不改冻结真源）

- `hardened_validate_solve_result()`：先调真实 `validate_solve_result`，再叠加 12 类绑定检查——A3-4 锁 `owner_confirmed`、solver 四字段与二进制 SHA、10.0% 容差逐项、演练禁用标记、两档 `input_sha256==sif_sha256` 且互异、`sourced_inputs.json` 严格校验与 SHA 绑定、`a1_material_sha256`/`a3_excitation_sha256` 必须等于来源文件派生 SHA。
- `hardened_validate_stage_c_result()`：先调真实 `validate_stage_c_result`，再叠加仿真冒充交叉校验——`source_of_truth` 禁用仿真/假设/演练词、`instrument_settings.model` 禁用合成标记、原始文件不得指向开发线演练目录或 `.vtu`/`.sif`、attestation 原件字段必须一致。
- 正例 `P1`：隔离临时目录形式合法夹具 + 内存锁副本（`owner_confirmed=true`）通过原门禁与强化门禁；`E0` 用真实锁（未确认）同一夹具被拒，证明强化层非恒拒也非恒放。

## 探针结果 20/20

- 基线 3：`B0` 真实锁未确认、`B1` 运行时绑定完整、`B2` U2 槽仅模板。
- 正例 1 + 锁拒 1：`P1`、`E0`。
- 阶段 B 篡改/来源 10：`E1` A1 SHA、`E2` A3 SHA、`E3` solver 版本、`E4` 容差、`E5` 来源文件 SHA、`E6` 输入 SIF SHA、`E7` 演练标记、`E8` 无依据回流声明、`E9` 20 项通用参数进主入口被拒、`E10` 开发线演练结果冒充被强化层拒。
- 阶段 C 冒充 4：`E11` 自签 attestation 被原校验器拒、`E12` 声明 `no_simulation_as_measurement=false` 被拒、`E13` SHA 对齐后的 `.vtu` 冒充被强化层拒。
- 形式边界披露 2：`D1`、`D2`（均为真实原校验器 `ok=True` 的可判定事实）。

## 红线与诚实边界

- 强化门禁**不验证 signer 身份与原件来源**，只封形式绑定缺口；P1 正例是在隔离夹具上证明可用性，不代表真实 A1 原件到位。
- 未改 `a3_4_lock.json`、`a3_b_skeleton.json`、`stage_b_runner.py`、`stage_c_plan.py`、契约、`preflight.json`、5 槽、阶段 A/B/C 落盘证据、候选 26 PCB、主线 CAM 归档与 `cam.json`；未写 `solve_result.json` 到真实目录；未调 `validate_solve_result` 关闭正式判据。
- U2 `blocked`、waive ≠ closed、生产 HOLD、不排名、分差 null、`ABC_NOT_ADMITTED` 10 项阻断、`--require-ready` 退出 2、未提交未推送，全部不变。
