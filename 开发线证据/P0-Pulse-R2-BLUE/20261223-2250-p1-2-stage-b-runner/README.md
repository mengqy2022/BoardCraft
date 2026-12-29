# P1-2 阶段 B · 参数化场求解执行器主体

**结论：主线主体已落盘并通过 26/26 探针；未执行真实 BLUE 场求解，未产出任何场量数值，骨架仍 `NOT_EXECUTED`，`ABC_NOT_ADMITTED`（10 项阻断）与生产 HOLD 均不变。**

正在使用 boardcraft-contest v1.0.0（底座 boardcraft v3.0.2）；适用 P1-2 开发线 / 阶段 B 离线主体。

## 主线做了什么

把此前已冻结、但尚未串起来的接口接成一条可复放主线：

1. `validate_runtime_bindings`：核对 A3-4 锁、两档 `.sif` 模板、两档 `mesh.header` 与 PCB / A2 / 骨架 / 求解器 / 许可的实测 SHA，漂移即拒。
2. `validate_sourced_inputs`：20 个 `<REQUIRED_A1_*>` / `<REQUIRED_A3_*>` 占位符逐项要求非空来源值 + `source_type` + `citation` + `owner`，拒绝 `guess` / `design_back_calculation` / `typical_curve` / 典型曲线 / 推定；A1 板厂能力原件须 SHA 一致且带完整 `attestation{signer,date,original_sha256}`；A3 来源文件 SHA 一致；A3-4 容差须责任人明示确认。
3. `render_case`：从两档模板替换 20 个占位符，校验无残留、锁定求解器 SHA 仍在，不改模板文件本身。
4. `run_level`：在隔离工作目录复制对应档 `elmer_view_L1` 网格、写 `case.sif`、真实调用锁定的 `ElmerSolver.exe`，捕获 stdout/stderr 并逐文件记录 `results/` 原始输出与 SHA。
5. `validate_quantities`：**执行器绝不生成、估算或插算三项关键量**，只接受责任人从真实原始输出提取的值，并强制绑定 `output_file` / `output_sha256` / `extraction_method`。
6. `assemble_and_validate`：组装 `p1-2-blue-return-solve-result-v1`，直接调用既有 `a3_b_skeleton.validate_solve_result`（含两档收敛容差、GND 口径、禁止无依据回流声明），**通过后才写 `solve_result.json`**；不写回 `a3_b_skeleton.json`。

## 文件与复放

| 文件 | 用途 |
| --- | --- |
| `stage_b_runner.py` | 主线主体（绑定/来源/渲染/执行/提取校验/结果校验） |
| `sourced_inputs.template.json` | 20 个占位符 + 逐项引文 + A1 原件 attestation + A3 来源文件 + 容差确认模板（全 `null`） |
| `quantity_extraction.template.json` | 三项关键量出处与提取方法模板（全 `null`） |
| `runner_state.json` | 只读状态 `MAINLINE_READY_NOT_EXECUTED` |
| `runner_probes.json` | 26/26 正反探针结果 |
| `refusal_probe.json` | 占位模板真实调用 `ElmerSolver` 拒解实证 |
| `verdict.json` | 机器可读结论 |

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
D="runs/P0-Pulse-R2-BLUE/20261223-2250-p1-2-stage-b-runner"
"$PY" -B "$D/stage_b_runner.py"                 # 只读状态
"$PY" -B "$D/stage_b_runner.py" --self-test     # 26/26 探针 + 真实拒解实证
# 正式测试（A1/A3 来源齐备、容差责任人确认后）：
"$PY" -B "$D/stage_b_runner.py" --run "$D/sourced_inputs.json" "$D/quantity_extraction.json" "$D/real_runs"
```

## 验证（实测）

- `--self-test` **26/26 PASS**：绑定链与 20 占位符 2 项、真实 ElmerSolver 拒解 1 项、隔离合成全链通过 2 项、各类负例 21 项（null 值、缺引文、guess 来源、禁词、缺 attestation、A1/A3 SHA 不符、容差未确认、占位符残留、绑定漂移、超容差、零容差、GND 未确认、无依据回流声明、关键量出处不符、单档、合成输入入真实入口等）。
- 真实拒解：`ElmerSolver.exe` 对未填占位模板退出非 0、`result_files=[]`，见 `refusal_probe.json`。
- 真实 `--run` 用空白模板实测 `REFUSED sourced_inputs`（退出 2，不写结果）。
- `replay_all.py` `PASS_REPLAY_ONLY`（26/9/7、hold=OK、`--require-ready` 退出 2）；规则门禁 OK；`ABC_NOT_ADMITTED` 10 项阻断不变。

## 边界与下一步

- 合成 stub 与夹具**仅验证编排与校验链**，显式标注 `SYNTHETIC_NOT_PHYSICAL`，不落盘为真实证据，不代表真实 ElmerSolver 场量结果。
- 执行器主体就绪 ≠ 场求解已执行：`a3_b_skeleton.json` 仍是 `NOT_EXECUTED`、`filled_values=0`；`p1_2_stage_gate` 的 `b_converged_solve_present` 与 `b_validate_solve_result_called` 仍阻断，属**预期**。
- 正式测试顺序：A1 板厂能力原件 + attestation 与 A3-1..3 来源值入 `sourced_inputs.json` → 求解责任人明示确认 A3-4 容差 → 责任人从真实 Elmer 输出提取三项关键量入 `quantity_extraction.json` → `--run` → 人工确认后由提交人正式回填 `a3_b_skeleton.json` 的 B 状态与 results → 复放 A/B/C 总准入。
- 未改契约、`preflight.json`、候选 26、A3-4 锁、模板、网格、骨架、工具源码、全局 Skill 与安全策略；未调 EDA 写操作、未代签、未填 `effective_uf`、未改生产状态；生产 HOLD、不排名、分差 null、未提交未推送。
