# 正式变更说明 · U2 验收判据（blocked）

| 字段 | 值 |
| --- | --- |
| 变更单号 | `CR-P1-1-U2-20261226` |
| 状态 | **APPROVED_AND_APPLIED · 方案 A**（2026-12-26 15:03 变更发起人签批选定方案 A 并执行完毕） |
| 起草日期 | 2026-12-26（GMT+8） |
| 适用工程 | `P0-Pulse-R2-BLUE` / BoardCraft F_Pulse_R2 |
| 变更对象 | `runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json` 中 `U2` 条目 |
| 现行状态 | `status=blocked`、`evidence=[]`、`evidence_type=supplier_confirmation` |
| 变更发起人 | 待填写（用户） |
| 技术复核 | 待填写 |
| 责任方签署 | 待填写（**不得由设计侧代签**） |

---

## 1. 变更摘要

U2 是投板前 16 项判据中唯一涉及「板厂镀后成品槽宽公差 ↔ 连接器插合配合尺寸」双主体比对的 `supplier_confirmation` 高信任判据。用户已于 2026-12-24 14:52 明示无法取得板厂回函并选择 `WAIVED_BY_USER`（放弃等待，非关闭判据）；2026-12-26 明确软件侧「直接使用通过规则，暂时规定这个」。

本说明把「U2 为何 blocked、有哪些可走的正式变更路径、每条路径要改什么与承担什么」写成可签批文档。**本说明本身不修改契约、不关闭 U2、不解除生产 HOLD。** 签批后须按第 4 节选定方案执行联动变更，方可生效。

## 2. 现状与事实依据

### 2.1 判据原文（契约未改）

| 字段 | 原文 |
| --- | --- |
| `id` | `U2` |
| `criterion` | 确认电镀后成品槽宽与 **0.50 mm 钻刀 / 0.70 mm 刀程**的关系 |
| `evidence_type` | `supplier_confirmation`（高信任类，须带四字段 `attestation`） |
| `owner` | PCB 板厂 / 连接器供应商 |
| `status` | `blocked` |
| `evidence` | `[]` |
| `acceptance_test` | 板厂书面成品槽宽公差 + 连接器厂家插合配合尺寸，二者可比；留原件与 SHA-256 |
| `remaining` | 需板厂成品槽宽公差与厂家配合尺寸，二者都缺。 |

`inbox/U2/` 目前仅有 `attestation.template.json`，**无责任方原件、无 `attestation.json`**。对照 `U1` 已 `closed`：有 HRO 原版图纸 PDF（SHA `a0596b55…e8fd59eafbd4a8d`）+ 签署方/日期/SHA 三字段 `attestation`。

### 2.2 已落盘且不可争议的事实

1. **判据文本与现行设计不同步**：U2 判据仍写 `0.50 mm 钻刀 / 0.70 mm 刀程`；现行主线自 12-24 槽补丁合入后为 **PTH 有铜槽 `0.60 × 1.20 mm`**（`T02C0.60000`，钻刀 0.60 / 刀程 0.60，焊盘 `1.00 × 1.70 mm`，X 向环宽 0.20 mm，长宽比 `2.000004`）。证据：`20261224-1250-cam-060-reexport/`、`20261224-1132-mainline-slot-060-merge/`。
2. **槽类型更正**：USB1 四个槽为 `plated=true` 的 PTH 金属化有铜槽，非 NPTH；`cam.json` 中 `NPTH_Through=4` 是 SW1/SW2 四角 Ø3.20 mm 安装孔。证据：`20261224-0930-slot-width-impact/`。
3. **公开工艺能力页覆盖设计窗口，但不含镀后槽宽公差**：嘉立创《PCB、FPC及SMT工艺加工能力总览》归档快照 `20261224-0915-public-source-probe/JLC_vtechnology_20261224.html`（SHA `ec737686c836c5583980093e554280075a124b947d395ac71927c52fac06b9d3`），原文含：有铜槽最小槽宽 `0.5 mm`（双面板）/ `0.35 mm`（多层板）、最小槽长 `1.0 mm`（双面板）/ `0.70 mm`（多层板）、「槽长宜 ≥2×槽宽」且举例「槽宽 0.6mm 时，槽长需 ≥1.2mm」；锣边成型公差 `±0.2 / ±0.1 mm`、插件孔径公差 `+0.13/−0.08 mm`。**页面无版本号、无电镀后成品槽宽公差、非针对本设计的书面确认**，且 U2 要求板厂与连接器厂家双主体尺寸可比。
4. **软件侧 DFM 规则通过**：`20261226-1010-fab-capability-dfm-rules/` 按用户 12-26「直接使用通过规则，暂时规定这个」的口径，判定 `DFM_FAB_CAPABILITY_RULES_PASS`（12 条 = 10 PASS / 0 FAIL / 1 NOT_APPLICABLE / 1 MANUAL_REVIEW）；该检查仅核对静态几何与公开工艺最小能力，不含实物测试、不构成供应商确认。
5. **放弃等待 ≠ 关闭**：`20261224-1455-p1-2-assumed-condition-drill/EXTERNAL_ORIGINALS_WAIVER.md` 第 1～4 条写明 `WAIVED_BY_USER` 不构造 attestation、不放宽门禁，投板/排名线 `BLOCKED`，撤销须用户明示并补齐责任方原件。
6. **门禁反例已验证**：`20261224-2320-p1-1-u2-gate-counterexamples/` 的 A1～A8、C1～C4 共 11 类关闭尝试全部被拒；B1/B2 披露 `check_preflight_closure.py` 是形式门禁（不验 signer 身份与原件来源、不锁 `evidence_type`），自签或降级属**代签/篡改**，禁止；即便形式通过，`pulse_preflight.py --r2 --require-ready` 仍退出 2。

### 2.3 当前全局状态（变更基线）

- 16 项判据：`7 closed / 1 partial / 8 blocked`；**非 closed 共 9 项，其中 U2 之外仍有 8 项**（`U3 / U4b / L2 / L3 / S2 / C1c / C1d` blocked，`C1b` partial）。
- `production_release=false`、`hardware_tested=false`、`effective_uf=null`、不排名、分差 `null`、`--require-ready` 退出 `2`、`ABC_NOT_ADMITTED` 10 项阻断。
- 双线：`dev=READY_FOR_OFFLINE_DEVELOPMENT | release=BLOCKED`。
- 证据清单 474 份 SHA 零漂移；全量离线回归 `48/48 PASS`（含 244 项单测）。

## 3. 变更动因

| # | 动因 | 说明 |
| --- | --- | --- |
| D1 | **契约文本过期** | U2 仍指向旧 `0.50/0.70` 刀参，与现行 `0.60/0.60` CAM 与主线文件不一致，后续责任方按判据回函会对错对象 |
| D2 | **公开能力已证实设计落在工艺窗口内** | 12-24 归档官方页原文举例直接命中 `0.6 → 1.2`，软件侧 DFM 规则 0 FAIL，设计侧已无可执行整改项 |
| D3 | **外部原件客观不可得** | 用户 12-24 明示无法取得板厂回函并已签 `WAIVED_BY_USER`；继续挂 `blocked` 不阻碍开发线，但需在契约层明确「暂不关闭」的正式处置，而非长期悬置 |

## 4. 变更方案（三选一，须签批后执行）

### 方案 A · 文本对齐 + 维持 `blocked`（**推荐，合规零风险**）

| 项 | 内容 |
| --- | --- |
| 改什么 | 仅修订 U2 的 `criterion`，把旧「0.50 mm 钻刀 / 0.70 mm 刀程」更新为现行「0.60 mm 钻刀 / 0.60 mm 刀程（PTH 有铜槽 0.60×1.20 mm）」；`remaining` 补充「公开工艺能力页与软件 DFM 规则已证实落在工艺窗口内，仅缺板厂镀后成品槽宽公差与连接器配合尺寸的可比书面原件」 |
| 不改什么 | `status=blocked`、`evidence_type=supplier_confirmation`、`evidence=[]`、`acceptance_test`、`status_counts`、`expected_exit_now=2`、生产 HOLD 全部不变 |
| 门禁影响 | `check_preflight_closure.py` 仍 0、`--require-ready` 仍 2、474 份清单刷新后复验、回归 48/48 口径不变 |
| 批准人 | 变更发起人（用户）单独签批即可；无需责任方签署 |
| 风险 | 无；U2 不关闭，投板/排名线仍 BLOCKED |

### 方案 B · 变更 U2 验收方式为「公开能力 + 软件 DFM 规则通过」（**风险接受，须明示**）

| 项 | 内容 |
| --- | --- |
| 改什么 | 修订 U2 的 `criterion`、`acceptance_test`、`evidence_type`（由 `supplier_confirmation` 改为设计侧可判类型）、`status`（`blocked` → `closed`）、`evidence`（登记公开页快照 SHA + DFM 结果 SHA + 风险接受签署）、`status_counts`、`expected_exit_now`、`external_inputs_required` |
| 不改什么 | 其余 8 项非 closed 判据、`production_release=false`、`hardware_tested=false`、`effective_uf=null`、不排名、分差 null、`ABC_NOT_ADMITTED` 10 项阻断 |
| 门禁影响 | **须同步修改门禁与反例口径**：`check_preflight_closure.py` 的高信任/禁止捷径规则、`u2_gate_counterexamples.py` 的 A1/A6/B2/C2 期望、`p1_readiness.py` 与证据清单；否则回归必然失败。改完 `--require-ready` **仍退出 2**（其余 8 项未闭环） |
| 批准人 | **必须由变更发起人（用户）签署风险接受**，明确「本变更不构成板厂或连接器厂家的供应商确认，镀后成品槽宽公差与插合裕度未经责任方验证，风险由变更发起人承担」；设计侧不得代签 |
| 风险 | 高：放弃双主体书面原件，插合裕度无实测/公差依据；须在 HANDOFF 与 ROADMAP 永久标注「U2 由风险接受关闭，非供应商确认」 |

### 方案 C · 维持现状（默认执行）

不改任何契约与门禁，U2 继续 `blocked`，`WAIVED_BY_USER` 继续生效，开发线照常、投板/排名线 `BLOCKED`。**本说明未获签批前，一律按方案 C 执行。**

## 5. 联动影响清单（签批执行时核对）

| 类别 | 对象 | 方案 A | 方案 B |
| --- | --- | --- | --- |
| 契约 | `preflight_closure.json` U2 条目 | 改文本，状态不变 | 改类型/状态/汇总/门禁期望 |
| 门禁 | `check_preflight_closure.py`、`pulse_preflight.py --r2 --require-ready` | 不变，退出 2 | 须同步变更并复验，退出仍 2 |
| 反例 | `20261224-2320-p1-1-u2-gate-counterexamples/` | 不变 | A1/A6/B2/C2 期望须重订 |
| 证据包 | `20261222-2335-replay-pack/evidence_pack_manifest.json`（474 份 SHA） | 刷新并复验 | 刷新并重订相关探针 |
| 放弃声明 | `EXTERNAL_ORIGINALS_WAIVER.md` | 补充文本对齐说明 | 须同步修订「waive ≠ closed」口径并明示风险接受 |
| 交接层 | `HANDOFF.md`、当日日志、`ROADMAP.md`、`CHANGELOG.md` | 追加记录 | 追加记录 + 永久风险标注 |
| 回归 | `20261224-2355-p1-2-offline-regression/offline_regression.py` | 48/48 口径不变 | 须重跑并更新对应 DEV/GATE 期望 |

## 6. 禁止事项（任何方案均不得突破）

1. 不得构造或代签 `attestation.json`，不得把 `signer` 写成板厂或连接器厂家（B1 反例已证明门禁形式可绕过，但属伪造）。
2. 不得把 `evidence_type` 私下降级为 `design_recheck` 以规避高信任校验（B2 反例）。
3. 不得用公开工艺页、假设参数、设计侧复算、拓扑分析或 DFM 规则结果冒充责任方书面原件（A2～A5 反例）。
4. 不得把 `status=partial` 写成 `closed`，不得在无实测时置 `production_release=true` 或 `hardware_tested=true`（`gate_contract.forbidden_shortcuts`）。
5. 不得在其余 8 项非 closed 判据未闭环时令 `--require-ready` 退出 0。

## 7. 审批与签署栏（留空，不得预填）

| 角色 | 姓名 / 主体 | 选择方案 | 日期 | 签署 |
| --- | --- | --- | --- | --- |
| 变更发起人（用户） | 用户（2026-12-26 15:03 明示「选 A，按推荐方案执行」） | ☑ A　□ B　□ C | 2026-12-26 | 已确认（对话明示） |
| 技术复核 | ＿＿＿＿＿＿ | □ 同意　□ 不同意 | ＿＿＿＿ | ＿＿＿＿＿＿ |
| 风险接受（仅方案 B 必填） | ＿＿＿＿＿＿ | □ 接受第 4 节 B 项风险 | ＿＿＿＿ | ＿＿＿＿＿＿ |
| 板厂 / 连接器厂家（仅合法原件闭环时） | ＿＿＿＿＿＿ | □ 原件已附并计 SHA | ＿＿＿＿ | ＿＿＿＿＿＿ |

**生效条件**：变更发起人签批选定方案；若选 B，还须单独签署风险接受；随后按第 5 节完成联动修改、刷新证据清单、重放门禁与全量回归，并在 HANDOFF 登记生效哈希。**在此之前，U2 仍为 `blocked`。**

## 8. 参考证据索引

| 证据 | 路径 | 关键值 |
| --- | --- | --- |
| 验收契约 | `runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json` | `U2 blocked`；`7/1/8`；`expected_exit_now=2` |
| 放弃声明 | `runs/P0-Pulse-R2-BLUE/20261224-1455-p1-2-assumed-condition-drill/EXTERNAL_ORIGINALS_WAIVER.md` | `WAIVED_BY_USER`；waive ≠ closed |
| U2 门禁反例 | `runs/P0-Pulse-R2-BLUE/20261224-2320-p1-1-u2-gate-counterexamples/README.md` | A1～A8 / B1～B2 / C1～C4 |
| 公开源快照 | `runs/P0-Pulse-R2-BLUE/20261224-0915-public-source-probe/JLC_vtechnology_20261224.html` | SHA `ec737686c836c5583980093e554280075a124b947d395ac71927c52fac06b9d3` |
| 槽宽影响与修正 | `runs/P0-Pulse-R2-BLUE/20261224-0930-slot-width-impact/`、`20261224-0950-slot-060-revision/` | PTH 有铜槽 `0.60×1.20 mm` |
| CAM 0.60 复核 | `runs/P0-Pulse-R2-BLUE/20261224-1250-cam-060-reexport/verdict.json` | `T02C0.60000` |
| 板厂问询函 | `runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/requests/U2_pcb_fab_confirmation.md` | 4 问；回传与验真要求 |
| 签署指南 | `runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/inbox/ATTESTATION_GUIDE.md` | 四字段与 `apply_batch1.py` 流程 |
| 软件侧 DFM | `runs/P0-Pulse-R2-BLUE/20261226-1010-fab-capability-dfm-rules/verdict.json` | `DFM_FAB_CAPABILITY_RULES_PASS`；12 条 0 FAIL |

### 口径核对留痕

`20261224-2320-p1-1-u2-gate-counterexamples/README.md` 第 5 节第 5 条写「其余 9 项非 closed 判据」，按 `preflight_closure.json` 实际 `status_counts`（7 closed / 1 partial / 8 blocked）核对，非 closed 总数为 9、**U2 之外为 8 项**；本说明采用核对后的准确数字。

---

## 9. 方案 A 生效记录（2026-12-26 15:03）

**签批**：用户明示「选 A，按推荐方案执行」。仅执行方案 A；方案 B 风险接受与责任方签署均不适用、未发生。

**实际改动**：`preflight_closure.json` 中仅 U2 的 `criterion` 与 `remaining` 两个字段，采用字节级精确替换保留 CRLF 476 行、无 BOM；其余 14 项判据、U2 其余 6 字段、`status_counts`、`gate_contract`、`external_inputs_required`、`preflight.json` 一字未改。

| 字段 | 改后全文 |
| --- | --- |
| `criterion` | 确认电镀后成品槽宽与现行 0.60 mm 钻刀 / 0.60 mm 刀程（PTH 有铜槽 0.60×1.20 mm）的关系 |
| `remaining` | 需板厂成品槽宽公差与厂家配合尺寸，二者都缺。公开工艺能力页与软件 DFM 规则已证实落在工艺窗口内，仅缺板厂镀后成品槽宽公差与连接器配合尺寸的可比书面原件。 |

**契约 SHA-256**：改前 `7725b866f812cdcb6a4629cd13dddc243d6f346945b50e8f2f16cc07e448f96b` → 改后 `b9e1402c6295b564fc2a389de1b5d6e4ffecad3484342f81b58846467bbc4905`（+197 字节）。

**验证**：`check_preflight_closure.py` OK（`7 closed / 8 blocked / 1 partial`，`expected_exit_now=2`）；证据清单刷新后 `474/474` SHA 零漂移；`p1_readiness.py --self-test` 11/11；全量离线回归 `48/48 PASS`（含 244 项单测）。

**状态不变**：U2 `status=blocked`、`evidence=[]`、`evidence_type=supplier_confirmation`、`acceptance_test`、`WAIVED_BY_USER`、生产 HOLD、不排名、分差 null、10 项阻断、`--require-ready` 退出 2 均保持；证据产物按交接口径留在本地、未推送。

### 联动绑定同步与排障留痕（方案 A 第 5 节「联动修改」实际执行）

改契约文本后首次全量回归 `39/48`：`p1_readiness_state` 一度判 `dev=BLOCKED_DEVELOPMENT`，9 项探针报 `contract_sha_drift`。根因是 9 个活跃脚本与 1 份运行计划 JSON 硬绑定旧契约 SHA `7725b866…`。按方案 A 第 5/7 节完成联动同步（**只替换绑定哈希，不改任何判据状态、门禁逻辑或历史结果文件**）：

1. 9 个活跃 `.py` 的 `EXPECTED_CLOSURE_SHA` / `BINDINGS["closure"]` 同步至 `b9e1402c…`：`p1_2_stage_gate.py`、`deferred_to_formal_test.py`、`stage_c_result_runner.py`、`stage_a_input_runner.py`、`stage_a_checklist.py`、`drill.py`、`convergence_drill.py`、`topology_reachability.py`、`dev_sif_renderer.py`。复跑回归 `47/48`。
2. 剩余 1 项 `stage_c_result_runner_selftest::runtime_bindings_intact`：同步 `20261223-1636-p1-2-stage-c-plan/stage_c_plan.json` 的 `input_bindings.files_sha256.closure` → `b9e1402c…`（新文件 SHA `071d2f16eb28dbb67a30ff4635323b019c6158dcc4e91dc1f6087379c8c04aaf`），并同步 `stage_c_result_runner.py` 的 `EXPECTED_PLAN_SHA` → `071d2f16…`。
3. 最终：证据清单 474/474 SHA 零漂移、`p1_readiness` 11/11、`dev=READY_FOR_OFFLINE_DEVELOPMENT | release=BLOCKED | contract=b9e1402c6295`、全量离线回归 **`48/48 PASS`**（含 244 项单测）。历史结果 JSON 与 `backup/` 中的旧 SHA 为当时快照，按最小必要改动原则未改。
