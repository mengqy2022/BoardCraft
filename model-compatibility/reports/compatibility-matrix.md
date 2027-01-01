# 模型兼容性矩阵与统一条件 E2E 报告（2026-12-30 基线，2027-01-01 更新）

> 对应总提示词 Phase 6。严格区分厂商、模型、模型版本、Agent 宿主、Agent 产品、Skill 接入方式与工具调用协议；未实际调用或身份未核验的模型一律 `NOT_TESTED`。

## 1. 模型级兼容性矩阵（Phase 6 §8.4）

| provider | model（可核验） | model_version | agent_host | agent_product | Case01 | Case02 | Case03 | 模型级状态 |
|---|---|---|---|---|---|---|---|---|
| 腾讯 | `hy4.1-flash`（宿主运行时注入 `CODEBUDDY_CURRENT_MODEL_ID`） | `hy4.1-flash` | WorkBuddy 5.14.2 | WorkBuddy | PASS | PASS | PASS | **PASS**（宿主自证、非第三方盲测；见第 2 节） |
| 腾讯（2026-12-11 表单混写轮次） | `UNVERIFIED_BY_HARNESS`（表单声称「混元」） | 空 | WorkBuddy | WorkBuddy | NOT_TESTED | NOT_TESTED | NOT_TESTED | **NOT_TESTED** |
| OpenAI | `UNVERIFIED_BY_HARNESS`（表单未指明底层模型） | 空 | Codex CLI | Codex | NOT_TESTED | NOT_TESTED | NOT_TESTED | **NOT_TESTED** |

**为什么历史表单轮次不是 PASS**：报名表单 `provenance.json` 的 `submitted_fields.model_vendors` 原文是「腾讯（混元 / WorkBuddy）」「OpenAI（Codex / 本工作区 .codex 配置）」，把厂商、声称模型与 Agent 产品写在同一字符串里；历史工程轮次无法证明当时底层模型的精确标识与版本，且不满足输入与目标对齐的统一条件。按 Phase 6 §8.4，不能把宿主轮次或产品名当作模型级 PASS。

**解阻条件**：在可核验 `provider`/`model`/`model_version` 的宿主中，以本目录 `cases/` 与 `expected/` 的统一条件逐案例运行并落盘 16 字段记录，再把对应格改为 `PASS`/`PARTIAL`/`FAILED`。

### 1.1 OpenAI/Codex 路径 A 自证现状（2027-01-01 暂缓）

- 已落盘只读身份自证脚本 [attest_model_identity.py](../attest_model_identity.py)，`--self-test` 5/5 PASS，用法见 [README.md](../README.md) 第 5 节；脚本只产 `model_identity_attestation`，不生成 `PASS` 运行记录。
- 本机 `~/.codex/config.toml` 声明 `model = "gpt-6.3-astra"`、`codex-cli 0.160.1`，但当前运行环境是 WorkBuddy 宿主（`CODEBUDDY_CURRENT_MODEL_ID=hy4.1-flash`）；脚本保守判 `UNVERIFIED`，静态配置不能证明 Codex 运行时实际使用的底层模型。
- **当前结论**：目前尚无法完成 Codex 宿主自证，OpenAI/Codex 模型级维持 `NOT_TESTED`，`e2e-summary.json` 的 `model_level_status=PARTIAL` 不变。**日后具备在 Codex CLI 宿主内实机运行自证脚本与核验版本快照的条件时再补跑**，不推测、不回填。

## 2. 模型级实测：腾讯 `hy4.1-flash`（2027-01-01）

- **身份证据**：WorkBuddy 运行时环境变量 `CODEBUDDY_CURRENT_MODEL_ID=hy4.1-flash`；结合系统身份 `Tencent Hunyuan Hy` 与 `hy` 前缀确定 `provider=腾讯`。不是从厂商宣传资料、模型名称或 API 文档推测。
- **执行方式**：同一 WorkBuddy 会话中由该底层模型按 `cases/Case01–03.json` 的统一提示词驱动执行；Case01 工程理解与 Case03 闭环验收由模型读取仓内证据并生成结构化输出，Case02 由模型分析缺陷、制定最小必要修改计划并编写/执行 EDA 驱动脚本 `runs/model-hy4.1-flash-20270101/outputs/Case02/driver_case02.py`，在一次性独立副本上真实调用 `lceda-pro` CLI / 图元 API，保存后销毁会话从磁盘重开核对。
- **机器检查**：Case01 9/9、Case02 11/11、Case03 9/9 全 PASS；输入工程哈希前后一致；原理图与 PCB DRC 0、飞线 0、`production_release=false`。
- **16 字段记录（`status=PASS`，`host_execution.model_identity_verified=true`）**：
  - [Case01-tencent-hy4.1-flash-20270101.json](../runs/Case01-tencent-hy4.1-flash-20270101.json)
  - [Case02-tencent-hy4.1-flash-20270101.json](../runs/Case02-tencent-hy4.1-flash-20270101.json)
  - [Case03-tencent-hy4.1-flash-20270101.json](../runs/Case03-tencent-hy4.1-flash-20270101.json)
- **证据目录**：[runs/model-hy4.1-flash-20270101/](../runs/model-hy4.1-flash-20270101/)（`logs/`、`outputs/Case01–03/`、`checks.json`、实机副本与执行脚本）。
- **局限（必须同时引用）**：身份证据属于宿主注入的**自报标识**，非第三方盲测 harness 独立 attestation；同一会话内模型驱动与自评，仅代表该宿主会话中的一次实测，不构成跨会话、跨版本保证或模型能力排名。`e2e-summary.json` 的 `model_level_status=PARTIAL`（多模型兼容性仅完成一个模型）。

## 3. 宿主级统一条件 E2E 实测结果（与模型级严格隔离）

统一条件：`boardcraft_version=1.0.0@ecb61df`（被测 Python 工具代码自该提交后未改动）；`eda_version=JLCEDA Pro 4.1.128.eafc08c8`；`cli_version=4.1.128.eafc08c8`；Python 3.13；`test_suite=model-compatibility-suite-v1`；EDA 模式 `HALF_OFFLINE`；输入哈希算法见 [README.md](../README.md)。

| 案例 | 任务 | 输入工程 | 宿主级结果 | 关键实测证据 |
|---|---|---|---|---|
| Case01 | 工程理解 | `examples/B_STM32_MinSys/repro_codex/BoardCraft_B_Codex/` | **PASS** | 19 器件 / 102 引脚 / 15 个已命名网 / 6 条原理图警告（SHOWDANDLING 3、CHECKFLOATPIN 2、ATTRMATCHCODE 1）/ 0 error；使用仓内保存证据，未冒充本次在线 DRC |
| Case02 | 工程修改 | `examples/D_0_20mA/repro_codex/BoardCraft_D_Codex/` | **PASS** | 真机 CLI 在独立副本上把 U6.7 原理图导线与标签、PCB 焊盘由 `+3V3` 改为 `GND`，删除错接铜线、重铺铜并补 GND 连线；保存后销毁会话从磁盘重开：U6.7 原理图/PCB 均 `GND`，原理图 0 error（1 warn ATTRMATCHCODE）、PCB DRC 0、飞线 0；原始输入工程哈希前后一致 |
| Case03 | 闭环验收 | `examples/D_0_20mA/repro_codex/U6_GND/BoardCraft_D_U6_GND/` | **PASS** | `pin_net_conflict=[]`、原理图 0 error、PCB DRC 0、飞线 0、重开一致；列出 3 项残余问题（ATTRMATCHCODE 警告、静态检查边界、未做 SI/PI/EMC/载流温升与制造验证）；`production_release=false` |

**16 字段宿主级记录（`status=NOT_TESTED`，`host_execution.host_status=PASS`）**：
- [Case01-host-20261230.json](../runs/Case01-host-20261230.json)
- [Case02-host-20261230.json](../runs/Case02-host-20261230.json)
- [Case03-host-20261230.json](../runs/Case03-host-20261230.json)

## 4. 复现命令

```bash
python -B model-compatibility/run_suite.py            # 运行全部三案例（宿主级）
python -B model-compatibility/run_suite.py Case02     # 仅运行工程修改案例（宿主级）
```

前置条件：嘉立创 EDA 专业版 CLI 可用（本机 `4.1.128.eafc08c8`），桥接已连接；`ONLINE` 模式下打开本地工程会自动切换为 `HALF_OFFLINE`，套件内置 warmup 与文档树异步加载等待。脚本每次使用全新副本目录，避免 EDA 按路径缓存文档树；输入工程零改动。

## 5. 工程发现（可复用）

1. `lceda-pro open --path` 必须传**正斜杠**路径；Windows 反斜杠会导致文档树加载失败（图页为空）。
2. 打开工程后原理图文档树**异步加载**，需轮询 `dmt_Schematic.getAllSchematicPagesInfo()` 至非空再调用图元 API。
3. 同一工程路径反复打开时 EDA 会缓存旧文档树，统一条件测试应使用一次性独立副本目录。
4. `ONLINE` 模式下 `mode switch --target half_offline` 返回 `MODE_SWITCH_LOCKED`，首次打开本地工程会自动降为 `HALF_OFFLINE`。

## 6. 边界

本矩阵验证的是「Agent 在统一条件下调用 BoardCraft Skill 完成工程理解／修改／验收的可复现性」，不构成模型能力排名；不含投板前实物测试、板厂书面原件、钢网或样件实测。
