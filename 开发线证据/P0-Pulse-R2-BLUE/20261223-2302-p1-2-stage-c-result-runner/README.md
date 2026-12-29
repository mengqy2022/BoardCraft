# P1-2 阶段 C：成果包执行器主体（开发线离线主体，未产出任何真实成果包）

**状态**：`MAINLINE_READY_NOT_EXECUTED`；`result_packages_emitted=0`；`stage_c_results/` 目录在真实工作区**不存在**；`stage_c_plan.json` 仍 `PLANNING_ONLY_NOT_EXECUTED`（28/28 计划探针不变）。
**对应缺口**：A/B/C 总准入 `p1_2_stage_gate.json` 的 `c_validate_result_called`（"no signed result package -> validate_stage_c_result has no subject"）。本主体补齐「责任方成果包 → 门禁执行 → 显式确认落盘」编排，不改变任何判据阈值。

## 复放

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
D="runs/P0-Pulse-R2-BLUE/20261223-2302-p1-2-stage-c-result-runner"
"$PY" -B "$D/stage_c_result_runner.py"               # 只读状态 -> runner_state.json
"$PY" -B "$D/stage_c_result_runner.py" --self-test   # 48/48 隔离正反探针 -> runner_probes.json
"$PY" -B "$D/stage_c_result_runner.py" --run "$D/result_package.template.json"   # 空白模板必拒（退出 2）
```

## 主线

1. **运行时绑定校验 `validate_runtime_bindings`**：固化 `stage_c_plan.json` / `stage_c_plan.py` 与 11 份输入绑定 SHA（含 PCB `0343af42…`、A2 `5e36f70b…`、骨架 `9615a183…`、preflight `63707777…`、closure `bb922d51…`），逐项实测；复调 `stage_c_plan.validate_inputs`；核对计划 `status=PLANNING_ONLY_NOT_EXECUTED`、`boundaries` 全 0/false、生产 HOLD 与 `effective_uf` 全 null。任一漂移即 `REFUSED_BINDINGS`。
2. **成果包门禁 `check_payload`** → **直接委派既有 `stage_c_plan.validate_stage_c_result`**：必填字段、`schema`/`pcb_sha256`/`plan_sha256`、`item_id`、四字段 `attestation`、`original_file` 安全相对路径与 SHA 双一致、`raw_data_files` 非空且逐项 SHA 实测一致、`source_of_truth` 禁场求解/设计复算/插算/估算/OCR/公开器件页、`instrument_settings.model` 非占位符、C3 五项前置全冻结。
3. **执行器侧附加防线**：拒绝 `_template_notice` 残留、占位符模板与请求作业单冒充原件或原始数据、`stage_c_results` 内文件冒充原始数据、合成夹具标记（`SYNTHETIC_NOT_PHYSICAL`）进入真实入口、`attestation` 与顶层 `original_file`/`original_sha256` 不一致。
4. **显式落盘 `run(..., emit_to=...)`**：默认只读 `DRY_RUN_VALIDATED`，绝不写文件；仅当 `emit_to` 精确等于 `runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/stage_c_results` 且全门禁通过才写 `<item_id>_<stem>.json`，写后复验，失败自动删除；路径不符即 `REFUSED_EMIT_TARGET`。

**执行器绝不生成、估算、插算或代签任何 `measured_value` / DFM 结论 / `attestation`；不写回 `stage_c_plan.json`，不自动关闭契约或生产 HOLD。**

## 验证（实测）

| 项 | 结果 |
|---|---|
| `stage_c_result_runner.py --self-test` | **48/48 PASS**（`runner_probes.json`：`verdict=PASS`，`failed=0`） |
| 空白模板 `--run` | `REFUSED_PAYLOAD`，退出 2，28 项错误（`refusal_probe.json`） |
| 真实 `stage_c_results/` | 不存在（`result_dir_exists=false`、`result_files_present=0`） |
| 隔离合成正例 | 仅在 `tempfile.TemporaryDirectory` 标注 `SYNTHETIC_NOT_PHYSICAL` 验证编排/落盘链；真实入口拒绝合成标记 |

自测覆盖：绑定链与计划 SHA、模板拒解、真实入口拒绝合成夹具、dry-run 不落盘、错误落盘目录拒绝、隔离目录落盘复验、C3 五项前置全冻结正例；以及 39 类负例（schema/pcb/plan SHA 错、未知 item_id、owner 占位/空、attestation 缺/占位/日期格式/SHA 非 64 hex/与顶层不一致、original_file 绝对/越界/不存在/指向请求模板或执行器模板/假 SHA、raw_data 空/缺 SHA/假 SHA/越界/指向请求模板或已落盘结果、forbidden source_of_truth、instrument.model/settings 占位、C3 前置未冻结或键错、模板通知残留、conclusion/measured_values 占位或合成标记、绑定漂移）。

## 正式测试顺序

1. 责任方（板厂/装配厂、样机实测、EMC/热）交付原件与原始实测/DFM 数据文件，落盘并取得 SHA-256 与签署 attestation 四字段。
2. 责任人照 `result_package.template.json` 填写 `result_package.json`（执行器不代填任何值或签署）。
3. `--run result_package.json` 只读 dry-run 确认全门禁通过。
4. 人工确认后由提交人显式 `--run result_package.json --emit-to runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/stage_c_results` 落盘，复放 `p1_2_stage_gate.py` 使 `c_validate_result_called` 有真实验收对象。
5. 「成果包验收通过」≠「阶段 C 关闭」：还需按正式流程补齐计划 `c_items`、共同制造条件与 6 测点实测，再谈 A/B/C 总准入与 P1-3。

## 边界

不证明 BLUE 回流已证实/证伪、可制造性批准、样机或 EMC/热实测结论；16 项契约仍 6/2/8、5 槽空、生产 HOLD、不排名、分差 null、`--require-ready` 退出 2；`ABC_NOT_ADMITTED` 10 项阻断不变（主体就绪 ≠ 责任方原件/实测到位）。未改契约、`preflight.json`、候选 26 PCB、A3-4 锁、两档网格、阶段 B 骨架与执行器、阶段 C 计划、工具源码、全局 Skill 与安全策略；未调 EDA 写操作、未代签、未填 `effective_uf`、未提交未推送。
