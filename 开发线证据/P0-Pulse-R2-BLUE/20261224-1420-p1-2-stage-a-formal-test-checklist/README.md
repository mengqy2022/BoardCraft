# P1-2 阶段 A · 正式测试执行清单（只读固化）

**结论**：把上一轮给出的「阶段 A 先做哪几项、什么顺序」整理成可勾选、可判定、可复放的正式测试执行清单；**清单本身不执行任何回填**，`FORMAL_TEST_CHECKLIST_READY_NOT_EXECUTED`、自检 23/23、绑定链 9/9、作业单 9/9、槽位 `1/5`。

正在使用 boardcraft-contest v1.0.0（底座 boardcraft v3.0.2）；适用 P1-2 正式测试执行顺序固化。

## 交付文件

| 文件 | 内容 |
| --- | --- |
| `FORMAL_TEST_CHECKLIST.md` | **主交付**：15 项可勾选清单（0 开工前复放 → 1 前置 SOP① → 2 前置 SOP② → 3 阶段 A 六步 → 4 关闭判据）、每项责任方/前置/动作/可判定验收/当前状态；6 条红线、5 项已完成冻结项、9 份可并行作业单 |
| `stage_a_checklist.py` | 只读状态构建 + 9 份关键文件 SHA 绑定 + 5 槽 attestation 四字段校验 + 门禁现状检查 + 隔离副本正反探针 |
| `stage_a_checklist.json` | 结构化清单（15 items / 6 redlines / 9 bindings / 9 request docs / current_state / errors） |
| `stage_a_checklist_probes.json` | 23/23 PASS 探针记录 |

## 复放

```bash
PY="D:/software/Programming/python.exe"
export PYTHONPATH="E:/Temp/BoardCraftGeometry"
D="runs/P0-Pulse-R2-BLUE/20261224-1420-p1-2-stage-a-formal-test-checklist"
"$PY" -B "$D/stage_a_checklist.py"              # 只读状态；errors=[] 才是清单可用
"$PY" -B "$D/stage_a_checklist.py" --self-test  # 23/23，合成夹具仅存临时目录
```

## 顺序依据（不是新口径）

- `20261223-2315-p1-2-formal-backfill-sop/README.md` 固定 8 步，阶段 A 是第③步；**不得跳步**。
- `20261223-2335-p1-2-stage-a-input-runner/README.md` 阶段 A 4 步：`validate_a1_shared_u2` 要求 A1 与 U2 共用同一份签署原件；`validate_a3_sourced` 要求 A3-1..3 附来源与文件 SHA；`validate_a3_4_and_policy` 要求 10% 容差责任人确认且不得私改。
- `20261223-2207-deferred-to-formal-test/deferred_to_formal_test.json` 13 项 `DEFERRED_TO_FORMAL_TEST`：需现实依据的输入统一延后到正式测试，接口占位符与机器门禁不放宽。

**排第一的是 A1**，因为它与 U2 是同一份原件（SOP 第①步的产物），并给阶段 B `.sif` 提供 Dk/Df/铜厚；**A2 已完成冻结**（14.142438 mm / 5 段、6/6 探针、已重绑 PCB `2e186399…`），禁止重做；A3-4 是零外部成本的纯签署动作；A3-1/2/3 在设计侧手里，正式测试时一次填完。

## 当前状态（由脚本实测）

`DEFERRED_TO_FORMAL_TEST_POLICY_ACTIVE`；SOP `next_step=1`；5 槽 `attested=1/5`（仅 U1，U2/3/4/5 无 `attestation.json`）；`a3_4_owner_confirmed=false`、`pct` 三项 10.0；`stage_a.status=PARTIAL_A2_A3_REGISTERED_ONLY`，A 的 3 项阻断未清；`blocking_count=10`；开发线 `READY_FOR_OFFLINE_DEVELOPMENT` / 投板线 `BLOCKED`；生产 HOLD 完整、`--require-ready` 退出 2。

## 探针覆盖（23 项）

正例 10 项：真实工作区无 errors、绑定链 9 项一致、9 份作业单在位、15 项清单、6 条红线、槽位 1/5、A3-4 未确认、两条线判定、stage_a PARTIAL、HOLD 完整。
负例 13 项：篡改 PCB / 契约 / 总准入（SHA 漂移）、缺作业单、延后策略漂移、stage_a 提前关闭、A1 检查提前通过、生产 HOLD 翻转、A3-4 容差提前确认 / 私改 pct、U2 用模板冒充 attestation、release_line 提前 READY、隔离副本自身干净。

## 边界

本目录只读固化顺序，不执行 SOP 任何一步；未代签、未构造 attestation、未填 `effective_uf`、未改契约 / `preflight.json` / 5 槽 / A2 几何 / A3/B 骨架 / A3-4 锁 / 总准入 / `p1_readiness` / 候选 26 PCB / 主线 CAM 归档与 `cam.json` / 工具源码 / 安全策略。合成夹具仅存 `tempfile.TemporaryDirectory()`，真实证据只读。

生产 HOLD、不排名、分差 null、`ABC_NOT_ADMITTED` 10 项阻断、`--require-ready` 退出 2、未提交未推送均不变。正式测试执行时按 `FORMAL_TEST_CHECKLIST.md` 逐项勾选并留证；**执行器验收通过 ≠ 阶段 A 关闭，阶段 A 关闭 ≠ 投板放行**（放行是 SOP 第 7 步）。
