# P1-2 阶段 A · 正式回填输入验收执行器主体（SOP 第③步）

**结论**：离线机器主体已落盘，**27/27 探针 PASS、空白模板真实拒解（26 项错误、退出 2）**；**未执行任何回填**，A1 原件、A3-1..3 来源值与 A3-4 容差责任人确认仍缺，`stage_a_geometry.json` 仍 `PARTIAL_A2_A3_REGISTERED_ONLY`，`ABC_NOT_ADMITTED` 10 项阻断与生产 HOLD 不变。

正在使用 boardcraft-contest v1.0.0（底座 boardcraft v3.0.2）；适用 P1-2 开发线 / 阶段 A 离线输入验收主体。

## 为什么补这一块

8 步正式顺序中，阶段 B 有 `stage_b_runner.py`、阶段 C 有 `stage_c_result_runner.py`，而第③步（阶段 A 输入收敛）此前只有几何生成器 `stage_a_geometry.py` 与冻结锁 `a3_4_lock.json`，缺少把「A1 原件 + A3 来源 + A3-4 确认」串成可复放拒解/验收的专属主体。本目录补齐该主体，**不代替责任方原件，不放宽任何判据**。

## 复放

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
D="runs/P0-Pulse-R2-BLUE/20261223-2335-p1-2-stage-a-input-runner"
"$PY" -B "$D/stage_a_input_runner.py"                                   # 只读状态
"$PY" -B "$D/stage_a_input_runner.py" --self-test                       # 27/27 隔离正反探针 + 真实拒解
"$PY" -B "$D/stage_a_input_runner.py" --run "$D/stage_a_inputs.template.json"  # 空白模板 REFUSED_PAYLOAD（退出 2）
```

## 主线

1. `validate_runtime_bindings`：冻结核对 7 份绑定 SHA（PCB `0343af42…`、A2 几何 `5e36f70b…`、A2 脚本 `a52982d5…`、A3-4 锁 `35bb8b18…`、骨架 `9615a183…`、契约 `bb922d51…`、preflight `63707777…`），并核对生产 HOLD、`effective_uf` 全 null、阶段 A 状态未被写回；漂移即 `REFUSED_BINDINGS`。
2. `validate_a1_shared_u2`：**直接复用 `apply_batch1.validate_inbox("U2")`**，要求 A1 板厂能力原件与 `inbox/U2` 为同一份带四字段 `attestation` 的签署原件，不得另填复印件或复印件 SHA。
3. `validate_a3_sourced`：A3-1 激励 / A3-2 端口 / A3-3 边界逐项要求非空来源值、单位、允许 `source_type`、引文 `citation`、责任人 `owner` 及 `source_file` 实测 SHA；拒绝 `guess` / `back_calculation` / 设计复算 / 族级典型曲线 / 模板或作业单冒充，拒绝合成标记进入真实入口。
4. `validate_a3_4_and_policy`：要求 A3-4 容差责任人 `owner_confirmed=true`、签署文件 SHA 一致、`pct` 与冻结锁逐项相等（不得私改 10%），并要求 `grounding_policy_acknowledged=true`。
5. 默认只读 `DRY_RUN_VALIDATED` / `REFUSED_PAYLOAD`，仅打印机器报告；可选 `--report <path>` 显式写报告，绝不写回 `stage_a_geometry.json`、`verdict.json`、`a3_4_lock.json`、契约或 `preflight.json`。

## 验证（实测）

| 项 | 结果 |
|---|---|
| `--self-test` | **27/27 PASS**（`runner_probes.json`）：绑定完整、空白模板拒绝、合成完整正例通过、合成载荷入真实入口被拒、25 类负例（U2 attestation 缺失/SHA 不符、A1 不共用、来源值 null/占位符、禁词、SHA 不符、模板冒充、A3-4 未确认/私改容差、GND 未确认、绑定漂移、生产状态翻转等） |
| 空白模板 `--run` | `REFUSED_PAYLOAD`，退出 2，26 项错误（`refusal_probe.json`） |
| 真实工作区 | `inbox/U2/attestation.json` 仍不存在，未构造任何 attestation；合成夹具仅存临时目录、标注 `SYNTHETIC_NOT_PHYSICAL` |

## 正式回填顺序（不跳步）

1. 第①步 U2 板厂能力原件与 `attestation.json` 入槽并经 `apply_batch1.py` 验收；
2. 责任人照 `stage_a_inputs.template.json` 填写 `stage_a_inputs.json`，A3-1..3 逐项给出有来源数值与源文件 SHA，A3-4 容差与 GND 口径由责任人明示签署；
3. 运行 `--run stage_a_inputs.json` 只读验收；人工确认后由提交人按正式流程回填阶段 A 状态与 A3-4 锁（`owner_confirmed=true`）；
4. 复放 `p1_2_stage_gate.py` 与阶段 B 执行器；**本执行器验收通过 ≠ 阶段 A 关闭**，不产生任何场量或实测结论。

## 边界

未执行 A/B/C 回填、未代签 attestation、未填 `effective_uf`、未改契约/`preflight.json`/5 槽/阶段 A-Geometry 与 B 骨架/候选 26 PCB/工具源码/全局 Skill/安全策略，未调 EDA 写操作；生产 HOLD、不排名、分差 null、`--require-ready` 退出 2、`ABC_NOT_ADMITTED` 10 项阻断不变。
