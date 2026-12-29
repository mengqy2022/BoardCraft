# P1-2 阶段 A · 正式测试执行清单

**性质**：只读交付物，供正式测试 / 放行时由提交人逐步勾选执行。开发阶段不执行、不代签、不填 `null` 值。
**决策依据**：用户 2026-12-23 22:06「跳过需要现实依据的内容，正式测试时再提供」；`20261223-2315-p1-2-formal-backfill-sop/README.md` 固定 8 步；`20261223-2335-p1-2-stage-a-input-runner/README.md` 阶段 A 4 步；`20261223-2207-deferred-to-formal-test/deferred_to_formal_test.json` 13 项延后清单。
**当前判定**：`DEFERRED_TO_FORMAL_TEST_POLICY_ACTIVE`；`next_step=1`、5 槽 `attested=1/5`、`a3_4_owner_confirmed=false`、`ABC_NOT_ADMITTED` 10 项阻断。正在使用 boardcraft-contest v1.0.0（底座 boardcraft v3.0.2）；适用 P1-2 正式测试执行顺序。

## 环境与复放

```bash
PY="D:/software/Programming/python.exe"
export PYTHONPATH="E:/Temp/BoardCraftGeometry"
D="runs/P0-Pulse-R2-BLUE/20261224-1420-p1-2-stage-a-formal-test-checklist"
"$PY" -B "$D/stage_a_checklist.py"              # 只读状态（含绑定链、槽位、门禁现状）
"$PY" -B "$D/stage_a_checklist.py" --self-test  # 隔离副本正反探针
```

勾选规则：**每项「可判定验收」必须留证后才打勾**；任一红线触发即整份清单作废，回到第 0 节复放。

---

## 0. 开工前复放（不产生任何写回）

- [ ] **FT-0.1 清单自检**：`stage_a_checklist.py --self-test` 全 PASS，`stage_a_checklist.json` 的 `errors=[]`、`verdict=FORMAL_TEST_CHECKLIST_READY_NOT_EXECUTED`。
- [ ] **FT-0.2 绑定链**：9 份关键文件 SHA 与 `deferred_to_formal_test.json.binding_chain.expected` 逐项一致（PCB `2e186399…`、契约 `7725b866f812`、preflight `4ffde6de…`、A2 几何 `833c285a…`、A3/B 骨架 `cbe069e7…`、A3-4 锁 `766ad050…`、SIF 清单 `518512dc…`、总准入 `97a05654…`、readiness `37e5c1b3…`）。
- [ ] **FT-0.3 9 份作业单在位**：见第 7 节清单；缺任何一份判 `missing_request_docs`，不得开工。

## 1. 前置 · SOP 第①步（当前唯一外部卡点）

- [ ] **FT-1.1 U2 板厂能力原件与签署 attestation 入槽** · 责任方：板厂 / 提交人
  - 前置：无。**SOP 不得跳步，这一项是阶段 A 的硬依赖。**
  - 动作：把板厂签署原件与 `attestation.json` 放入 `runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/inbox/U2/`；`apply_batch1.py` 默认 dry-run → 人工确认 → `--apply`；再跑 `check_preflight_closure.py`。
  - 可判定验收：`attestation.json` 四字段非占位（`signer` 非空、`date` 为 `YYYY-MM-DD`、`original_sha256` 64 位小写 hex 且与同目录原件实测 SHA 一致）；契约 `groups.USB1.criteria[0]` 的 U2 判据转 `closed`；不得用 `attestation.template.json` 或 `fab_confirmation_request.md` 冒充。
  - 当前：`BLOCKED_EXTERNAL`（`inbox/U2/` 只有模板；`fab_confirmation_request.md` 是请求不是回函）。回函须覆盖镀后成品槽宽公差、X 向 0.20 mm 环宽 DFM 结论、换算检验口径、能力版本号与生效日期。

- [ ] **FT-1.2 C1b 厂家逐点数据与严格口径** · 责任方：厂家 / 用户当次决策
  - 前置：FT-1.1 同批。
  - 动作：取得独立 aging 逐点 DCBias/TCC 系列与精确封装码 `...E` 归属官方确认；`apply_batch1.py --accept-c1b` 仅在用户明示口径后执行。
  - 可判定验收：`c1b_official_curves.json` 与契约 C1b 判据一致且口径明示；**不得**用族级典型曲线或公开器件页替代。

## 2. 前置 · SOP 第②步（顺序在前，但不是阶段 A 的直接依赖）

- [ ] **FT-2.1 契约批次 2/3 与 16 项全 closed** · 责任方：责任方 / 提交人
  - 前置：FT-1.1、FT-1.2。
  - 动作：`inbox/3`、`inbox/4`、`inbox/5` 原件 + 四字段 attestation 入槽；`apply_batch23.py` dry-run → 人工确认 → `--apply`；16 项判据全 closed 后由提交人改写 `preflight.json` 并同步契约 binding SHA（注意先刷新 `batch23_inputs_manifest.json` 的 `binding.closure_contract.sha256`，否则报 stale）。
  - 可判定验收：`check_preflight_closure.py` 16/16 closed；`--r2 --require-ready` 仍退出 2（放行是 SOP 第 7 步，不是本步）。

## 3. 阶段 A 正式回填 · SOP 第③步（顺序固定，不得并行关闭依赖）

- [ ] **FT-3.1 A1 层叠与材料** · 责任方：板厂 / 求解责任人
  - 前置：FT-1.1。
  - 动作：使用 **与 U2 同一份签署原件**（执行器 `validate_a1_shared_u2` 直接复用 `apply_batch1.validate_inbox("U2")`，不得另填复印件或复印件 SHA），写入共同制造条件清单；为阶段 B `.sif` 提供 Dk/Df/铜厚/阻焊/公差。
  - 可判定验收：A1 原件 SHA 与 `inbox/U2` 原件实测 SHA 相同；`stage_a_inputs.json.a1_capability` 的 `shared_with_u2`、`capability_version`、`original_file`、`original_sha256`、`attestation` 全部非占位。

- [ ] **FT-3.2 A3-4 容差与 GND 口径确认** · 责任方：求解责任人
  - 前置：FT-3.1（工具链已锁，此项为纯签署动作，可与 3.3 并行准备）。
  - 动作：责任人明示确认 10% 收敛容差并签署；`a3_4_lock.json` 的 `owner_confirmed` 置 `true`；在输入中给出 `grounding_policy_acknowledged=true`。
  - 可判定验收：`pct` 三项（`return_impedance_ohm_pct` / `peak_current_density_A_per_m2_pct` / `return_path_length_mm_pct`）与冻结锁逐项相等、均为 10.0，**不得私改**；确认文件 SHA 一致；GND 口径按用户 2026-12-23 15:18 明示（L1/L2 双面 GND 铺铜 + 缝合过孔，仅作模型假设，不证明高频回流）。

- [ ] **FT-3.3 A3-1 激励 / A3-2 端口 / A3-3 边界来源值** · 责任方：设计侧
  - 前置：FT-3.1；按 `stage_a_inputs.template.json` 填 `stage_a_inputs.json`。
  - 动作：A3-1 波形 / 幅值 / `freq_min_hz` / `freq_max_hz` / `rise_time_s`（出处：原理图 + BOM + MCU 固件中 PA9 的 GPIO/TIM 配置）；A3-2 `source_pad=U2.30`、`load_pad=R8.1`、参考地定义；A3-3 相对 A2 的 200 mil 近端窗口之求解域、吸收/开放边界、参考地边界。每项须给 `value` / `unit` / `source_type` / `citation` / `owner` / `source_file` / `source_sha256`。
  - 可判定验收：`validate_a3_sourced` 通过；拒绝 `guess`、设计复算、族级典型曲线、模板或作业单冒充；**整板 SI 条件（SWD ≤1 MHz / I²C 100 kHz，已登记 `SR-1: usable_as_blue_excitation=false`）与 GND 结构口径不得充当 BLUE 激励**。

- [ ] **FT-3.4 执行器只读验收** · 责任方：提交人
  - 前置：FT-3.1、3.2、3.3 全部落盘。
  - 动作：`"$PY" -B .../20261223-2335-p1-2-stage-a-input-runner/stage_a_input_runner.py --run .../stage_a_inputs.json`（可选 `--report <path>` 显式写报告）。
  - 可判定验收：返回 `DRY_RUN_VALIDATED` 且 `errors=[]`；空白模板应 `REFUSED_PAYLOAD` 退出 2、26 项错误（可用 `refusal_probe.json` 对照）；执行器 27/27 探针仍 PASS。

- [ ] **FT-3.5 人工确认与正式回填** · 责任方：用户确认 → 提交人执行
  - 前置：FT-3.4 报告经人工确认。
  - 动作：由提交人按正式流程回填阶段 A 状态与 A3-4 锁（`owner_confirmed=true`）；执行器**绝不写回** `stage_a_geometry.json`、`verdict.json`、`a3_4_lock.json`、契约或 `preflight.json`。
  - 可判定验收：回填后 `p1_2_stage_gate.py` 的 `stage_a.status` 不再是 `PARTIAL_A2_A3_REGISTERED_ONLY`。

- [ ] **FT-3.6 复放门禁与阶段 B 执行器** · 责任方：提交人
  - 前置：FT-3.5。
  - 动作：`p1_2_stage_gate.py`、阶段 B 执行器 `stage_b_runner.py --run`、证据包清单刷新与 `verify_evidence_pack.py --self-test`、`replay_all.py`。
  - 可判定验收：总准入中 A 的 3 项阻断（`a_stage_closed`、`a1_materials_attested`、`a3_sourced_values_filled`）转 ok；阶段 B 仍须 `validate_solve_result` 通过，两档网格原始数据/日志/SHA 齐备。

## 4. 阶段 A 关闭判据（全部满足才打勾）

- [ ] **FT-4.1** `p1_2_stage_gate.json` 的 `stage_a.ok=true`、`status` 不再是 `PARTIAL_A2_A3_REGISTERED_ONLY`。
- [ ] **FT-4.2** A2 几何绑定链仍 `ok=true`（`a2_binds_pcb` / `a2_verdict_binds_pcb`），6/6 负例探针通过。
- [ ] **FT-4.3** 生产 HOLD 完整：`--r2 --require-ready` 仍退出 2、`production_release`/`hardware_tested` = false、`effective_uf` 全 null、不排名、分差 null；总准入仍 `ABC_NOT_ADMITTED`（阶段 B/C 未关，10 项阻断中 A 的 3 项已清零）。**阶段 A 关闭 ≠ 投板放行，放行是 SOP 第 7 步。**

## 5. 已完成冻结项（禁止重做、禁止改写）

| 项 | 状态与绑定 |
| --- | --- |
| A2 几何细化 | `DONE_FROZEN`：14.142438 mm / 5 段、6/6 负例探针；主线合入后已重绑 PCB `2e186399…`。**PCB 再改须重生成 A2 基线并连锁刷新 7 处活跃基线** |
| A3-4 工具链锁 | Elmer `26.2-main (Rev b9ae2cf)`、二进制 SHA `5c482392…`、GPL-2.0、标准算例相对误差 `2.185219e-08`；仅容差签署待办 |
| 两档网格输入 | 粗 `0.254 mm`（25,558 单元）/ 细 `0.127 mm`（100,100 单元），19/19 探针 |
| 参数化 `.sif` 模板 | 20 个 `<REQUIRED_A1_*>` / `<REQUIRED_A3_*>` 占位符、零物理数值、Elmer 拒解实证，14/14 |
| 阶段 A 输入执行器 | 27/27、空白模板拒解；`MAINLINE_READY_NOT_EXECUTED` |
| 当前版 CAM 重导出复核 | `CAM_060_REEXPORT_SLOT_CHECK_PASS`（9/9）；**归档替换与 `cam.json` 更新不属阶段 A，留正式测试/放行时由提交人按流程做** |

## 6. 红线（任一条触发即清单作废）

1. 不得代签或构造 `attestation`；5 槽高信任类必须由责任方原件与签署信息落盘。
2. 不得用占位符模板、请求作业单、OCR、设计复算、族级典型曲线或公开器件页冒充责任方原件或来源值。
3. 不得猜测/推定 `effective_uf`，不得把场求解、插算或估算冒充实测。
4. 不得直接改 `production_release` / `hardware_tested` / `preflight.json` 绕过 `--require-ready`。
5. 不得把「离线主体就绪」或「机器门禁通过」说成 BLUE 回流已证实、DFM 批准或 `ABC_ADMITTED`；不得把执行器验收通过说成阶段 A 关闭。
6. 不得跳步或并行关闭依赖；A1 与 U2 必须同一份原件。

## 7. 开发阶段可并行发出（不属本清单执行）

9 份作业单现在即可发出，让外部并行准备，正式测试时直接入槽：

- `20261222-2240-batch1-external-inputs/requests/`：`C1b_datasheet_request.md`、`U1_supplier_confirmation.md`、`U2_pcb_fab_confirmation.md`
- `20261222-2340-batch23-inputs/requests/`：`B2_3_stencil_assembly.md`、`B2_4_sample_mechanical.md`、`B3_5_prototype_measurement.md`
- `20261223-1636-p1-2-stage-c-plan/requests/`：`C1_fab_assembly_dfm.md`、`C2_prototype_measurement.md`、`C3_emc_thermal_plan.md`
- 板厂确认请求：`20261224-0950-slot-060-revision/fab_confirmation_request.md`（长周期，一份回函解 U2 / A1 / C1 三个卡点，性价比最高）

## 8. 状态声明

本清单为**只读顺序固化**，不执行任何回填、不代签、不填 `effective_uf`、不改契约 / `preflight.json` / 5 槽 / 阶段 A-B-C 落盘证据 / 候选 26 PCB / 主线 CAM 归档 / `cam.json` / 工具源码 / 安全策略。当前：开发线 `READY_FOR_OFFLINE_DEVELOPMENT`、投板线 `BLOCKED`、生产 HOLD、不排名、分差 null、`--require-ready` 退出 2、未提交未推送。
