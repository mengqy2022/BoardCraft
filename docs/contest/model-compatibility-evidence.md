# 模型兼容性证据（Phase 6 口径）

> **口径时点**：2027-01-01（`HEAD=cad58ab`）。本文件汇总 `model-compatibility/` 的真实运行证据，严格执行「厂商 / 模型 / 模型版本 / Agent 宿主 / Agent 产品」分层，**模型级与宿主级分开判定**。
> **依据**：[model-compatibility/README.md](../../model-compatibility/README.md)、[16 字段 Schema](../../model-compatibility/schema/run-record.schema.json)、[兼容性矩阵](../../model-compatibility/reports/compatibility-matrix.md)、[E2E 汇总](../../model-compatibility/reports/e2e-summary.json)。

## 1. 统一条件

| 维度 | 值 |
|---|---|
| 套件 | `model-compatibility-suite-v1` |
| BoardCraft 版本 | `1.0.0@ecb61df`（当前检查点 `cad58ab` 未改变 E2E 相关代码与判据） |
| EDA 版本 / 模式 | `4.1.128.eafc08c8` / `HALF_OFFLINE` |
| Python | 3.13.12（记录中的运行解释器） |
| 输入工程 | 完全相同的公开仓未修改原件，输入 SHA256 记录于各运行记录 |
| 提示词与验收标准 | `model-compatibility/cases/Case01–03.json` 与 `expected/Case01–03.json` |
| 一键复跑 | `python -B model-compatibility/run_suite.py`（单案例可加 `Case01` / `Case02` / `Case03`） |

## 2. 分层结论

| 层次 | 状态 | 说明 |
|---|---|---|
| **模型级（腾讯 `hy4.1-flash`，2027-01-01）** | **3/3 PASS** | 身份来自宿主运行时 `CODEBUDDY_CURRENT_MODEL_ID=hy4.1-flash`，三份 16 字段记录 `status=PASS` 并附 `model_identity_attestation`；属宿主自证、非第三方盲测，见 [兼容性矩阵](../../model-compatibility/reports/compatibility-matrix.md) 第 2 节 |
| **模型级（历史表单混写轮次、OpenAI/未指明底层模型）** | **NOT_TESTED** | 报名表单原文将厂商、声称模型与 Agent 产品混写；底层模型身份与版本无法由宿主反推核验，按 Phase 6 §8.4 不得记 PASS。三份 16 字段宿主级记录 `status=NOT_TESTED`，`provider`/`model`/`model_version` 记 `UNVERIFIED_BY_HARNESS` |
| **宿主级**（统一条件 E2E，WorkBuddy 宿主） | **3/3 PASS** | 真实执行结果隔离在 `host_execution.host_status` 与 `runs/logs/`、`runs/outputs/`，不污染模型级字段 |

## 3. 三案例实测摘要

| 案例 | 宿主级 | 关键实测 | 运行记录 |
|---|---|---|---|
| Case01 工程理解 | **PASS** | 19 器件 / 102 引脚 / 15 个已命名网 / 6 条原理图警告（SHOWDANDLING 3、CHECKFLOATPIN 2、ATTRMATCHCODE 1）/ 0 error；明确标注取自保存证据而非本次在线 DRC | [Case01-host-20261230.json](../../model-compatibility/runs/Case01-host-20261230.json) |
| Case02 工程修改 | **PASS** | 在 D 例**独立副本**经 EDA API 把 U6.7 原理图导线+网络标签、PCB 焊盘由 `+3V3` 改为 `GND`，删错接铜线、重铺铜并补 GND 连线；保存后销毁会话从磁盘重开：U6.7 原理图/PCB 均 `GND`、原理图 0 error、PCB DRC 0、飞线 0、原始输入哈希零变化 | [Case02-host-20261230.json](../../model-compatibility/runs/Case02-host-20261230.json) |
| Case03 闭环验收 | **PASS** | `pin_net_conflict=[]`、DRC 0、飞线 0、重开一致；列出 3 项残余问题，`production_release=false` | [Case03-host-20261230.json](../../model-compatibility/runs/Case03-host-20261230.json) |

## 4. 厂商配置与口径澄清

`model-compatibility/providers/` 将腾讯与 OpenAI 配置为独立记录，另附 `provider-template.json`；[provenance.json](../../provenance.json) 保留表单原文并新增 `model_vendors_clarification` 说明厂商/声称模型/Agent 产品混写；[目标验收表](../赛事/目标验收表.md) G-10 已诚实降级为「表单字段真实，模型级兼容性未验证」。

## 5. 复现注意事项（已固化进套件）

1. `lceda-pro open --path` 须用**正斜杠**，Windows 反斜杠会导致文档树加载失败。
2. 打开后原理图文档树**异步加载**，需轮询 `dmt_Schematic.getAllSchematicPagesInfo()` 至非空。
3. 同一路径反复打开会命中 EDA 文档树缓存，统一条件测试须用一次性独立副本目录。
4. `ONLINE` 模式 `mode switch` 被锁，首次打开本地工程会自动切 `HALF_OFFLINE`。
