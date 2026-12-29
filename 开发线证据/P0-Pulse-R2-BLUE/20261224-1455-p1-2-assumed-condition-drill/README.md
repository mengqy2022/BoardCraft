# P1-2 开发线换思路 · 假设工况演练 + 外部原件放弃声明

**结论**：用户明示无法获得板厂回函后，开发线不再等待 U2/A1 等外部责任方原件，改走不依赖外部输入的离线演练。两档网格已**真调本地 ElmerSolver 跑通**（coarse / fine 均 `exit=0`、各 2 个结果文件），`--self-test` **19/19 PASS**；演练结果标 `SYNTHETIC_NOT_PHYSICAL` / `NOT_EVIDENCE`，不关任何判据、不解除生产 HOLD。

正在使用 boardcraft-contest v1.0.0（底座 boardcraft v3.0.2）；适用 P1-2 开发线口径变更与离线求解链演练。

## 为什么换

U2 是契约 `preflight_closure.json` 16 项判据中的 `supplier_confirmation` 高信任类，要的是镀后成品槽宽公差、X 向 0.20 mm 环宽 DFM 结论、能力版本号与生效日期——只有板厂能给、也只有板厂能负责；作业单明确公开能力网页与设计侧复算不能替代书面确认。既然拿不到回函，这条验收路径本身不成立。但**不能**用通用参数冒充板厂原件去关 U2/A1：`sourced_inputs.template.json` 的 `forbidden_source_types` 含 `guess` / `typical_curve` / `family_level_datasheet` / `design_back_calculation`，`validate_sourced_inputs` 还要求 A1 原件带 `attestation` 且 SHA 一致；那样做等于拆掉门禁。

## 交付文件

| 文件 | 内容 |
| --- | --- |
| `EXTERNAL_ORIGINALS_WAIVER.md` | **B 放弃声明**：`WAIVED_BY_USER`，放弃「等外部原件作为开发线前置」，明确 waive ≠ closed、门禁一条不放宽、后果自担、撤销条件 |
| `assumed_inputs.json` | 演练参数表（通用工程假设 / 数值方法参数，每项标依据与 `NOT_SOURCED`）、正式模板 20 占位符清单、4 条禁止解释 |
| `drill.py` | 只读绑定校验 + 生成标准 Elmer 语法 `.sif` + 隔离副本两档真跑 + 报告红线校验 + 隔离副本探针 |
| `verdict.json` / `drill_probes.json` | `ASSUMED_CONDITION_DRILL_ONLY_NOT_EVIDENCE`、19/19 PASS |
| `work/coarse/`、`work/fine/` | 网格副本、`case.sif`、`elmer_stdout.log` / `elmer_stderr.log`、`results/` 原始输出 |

## 复放

```bash
PY="D:/software/Programming/python.exe"
D="runs/P0-Pulse-R2-BLUE/20261224-1455-p1-2-assumed-condition-drill"
"$PY" -B "$D/drill.py"               # 真跑两档（隔离副本，覆盖 work/）
"$PY" -B "$D/drill.py" --self-test   # 19/19，合成夹具仅在临时目录
"$PY" -B "$D/drill.py" --verify-only # 只读复核已落盘报告
```

## 两档实测（求解链观察，非物理量）

| 档 | 网格 | exit | 结果文件 | 稳态收敛范数（日志） | 耗时 |
| --- | --- | --- | --- | --- | --- |
| coarse | 0.254 mm / 12,782 节点 | 0 | 2 | 0.22797574 | 0.43 s |
| fine | 0.127 mm / 50,053 节点 | 0 | 2 | 0.22905601 | 0.87 s |

用 `StatCurrentSolve`（`Static Current` 方程、通用铜导电率假设、体电流源 + 窗口边界接地）产生非平凡解，验证工具链 / 网格 / 求解器 / 两档输出链路可用；**不是** BLUE 回流阻抗、电流密度或回流路径长度，不做两档收敛验收，不调用 `validate_solve_result`，不写 `solve_result.json`。

## 关键边界

- 正式参数化 `.sif` 模板（coarse/fine）与 20 个 `<REQUIRED_*>` 占位符**逐字节未动**；演练另写标准 Elmer 语法的 `work/*/case.sif`，不替换模板、不回填 `sourced_inputs.json`。
- 12 份绑定文件 SHA 实测一致（`ElmerSolver.exe` `5c482392…`、两档 `mesh.header`、A3-4 锁 `766ad050…`、总准入 `97a05654…`、骨架 `cbe069e7…`、契约 `7725b866f812`、preflight `4ffde6de…` 等）；未写回骨架 / 门禁 / 契约 / `p1_readiness` / 候选 26 PCB。
- 探针 19/19：含假设值泄漏进正式模板、绑定漂移、演练结果标 evidence、宣称关闭判据、调用结果校验器、缺档 / 缺结果文件 / 占位符残留等负例。
- **waive ≠ closed**：U2 仍 `blocked`、16 项契约状态不变、不代签不构造 attestation；投板/排名线永久 `BLOCKED`，生产 HOLD、不排名、分差 null、`--require-ready` 退出 2、`ABC_NOT_ADMITTED` 10 项阻断全部不变。

## 下一步

开发线可继续做不依赖外部原件的内容：基于 A2 几何的纯几何/拓扑回流路径可达性分析、归档复核、门禁反例、文档提交推送。撤销 waive 并补齐全部责任方原件后，才按 SOP 恢复投板/排名线顺序。
