# 模型兼容性矩阵与统一条件 E2E 报告（2026-12-30）

> 对应总提示词 Phase 6。严格区分厂商、模型、模型版本、Agent 宿主、Agent 产品、Skill 接入方式与工具调用协议；未实际调用或身份未核验的模型一律 `NOT_TESTED`。

## 1. 模型级兼容性矩阵（Phase 6 §8.4）

| provider | model（可核验） | model_version | agent_host | agent_product | Case01 | Case02 | Case03 | 模型级状态 |
|---|---|---|---|---|---|---|---|---|
| 腾讯 | `UNVERIFIED_BY_HARNESS`（表单声称「混元」） | 空 | WorkBuddy | WorkBuddy | NOT_TESTED | NOT_TESTED | NOT_TESTED | **NOT_TESTED** |
| OpenAI | `UNVERIFIED_BY_HARNESS`（表单未指明底层模型） | 空 | Codex CLI | Codex | NOT_TESTED | NOT_TESTED | NOT_TESTED | **NOT_TESTED** |

**为什么不是 PASS**：报名表单 `provenance.json` 的 `submitted_fields.model_vendors` 原文是「腾讯（混元 / WorkBuddy）」「OpenAI（Codex / 本工作区 .codex 配置）」，把厂商、声称模型与 Agent 产品写在同一字符串里；历史工程轮次无法证明当时底层模型的精确标识与版本，且不满足非盲测、输入与目标对齐的统一条件。按 Phase 6 §8.4，不能把宿主轮次或产品名当作模型级 PASS。

**解阻条件**：在可核验 `provider`/`model`/`model_version` 的宿主中，以本目录 `cases/` 与 `expected/` 的统一条件逐案例运行并落盘 16 字段记录，再把对应格改为 `PASS`/`PARTIAL`/`FAILED`。

## 2. 宿主级统一条件 E2E 实测结果（与模型级严格隔离）

统一条件：`boardcraft_version=1.0.0@ecb61df`；`eda_version=JLCEDA Pro 4.1.128.eafc08c8`；`cli_version=4.1.128.eafc08c8`；Python 3.13.14（PIL 12.2.0 / shapely 2.2.0 / scipy 1.17.1）；`test_suite=model-compatibility-suite-v1`；EDA 模式 `HALF_OFFLINE`；输入哈希算法见 [README.md](../README.md)。

| 案例 | 任务 | 输入工程 | 宿主级结果 | 关键实测证据 |
|---|---|---|---|---|
| Case01 | 工程理解 | `examples/B_STM32_MinSys/repro_codex/BoardCraft_B_Codex/` | **PASS** | 19 器件 / 102 引脚 / 15 个已命名网 / 6 条原理图警告（SHOWDANDLING 3、CHECKFLOATPIN 2、ATTRMATCHCODE 1）/ 0 error；使用仓内保存证据，未冒充本次在线 DRC |
| Case02 | 工程修改 | `examples/D_0_20mA/repro_codex/BoardCraft_D_Codex/` | **PASS** | 真机 CLI 在独立副本上把 U6.7 原理图导线与标签、PCB 焊盘由 `+3V3` 改为 `GND`，删除错接铜线、重铺铜并补 GND 连线；保存后销毁会话从磁盘重开：U6.7 原理图/PCB 均 `GND`，原理图 0 error（1 warn ATTRMATCHCODE）、PCB DRC 0、飞线 0；原始输入工程哈希前后一致 |
| Case03 | 闭环验收 | `examples/D_0_20mA/repro_codex/U6_GND/BoardCraft_D_U6_GND/` | **PASS** | `pin_net_conflict=[]`、原理图 0 error、PCB DRC 0、飞线 0、重开一致；列出 3 项残余问题（ATTRMATCHCODE 警告、静态检查边界、未做 SI/PI/EMC/载流温升与制造验证）；`production_release=false` |

**16 字段记录**（`status=NOT_TESTED`，`host_execution.host_status=PASS`）：
- [Case01-host-20261230.json](../runs/Case01-host-20261230.json)
- [Case02-host-20261230.json](../runs/Case02-host-20261230.json)
- [Case03-host-20261230.json](../runs/Case03-host-20261230.json)

## 3. 复现命令

```bash
python -B model-compatibility/run_suite.py            # 运行全部三案例
python -B model-compatibility/run_suite.py Case02     # 仅运行工程修改案例
```

前置条件：嘉立创 EDA 专业版 CLI 可用（本机 `4.1.128.eafc08c8`），桥接已连接；`ONLINE` 模式下打开本地工程会自动切换为 `HALF_OFFLINE`，套件内置 warmup 与文档树异步加载等待。脚本每次使用全新副本目录，避免 EDA 按路径缓存文档树；输入工程零改动。

## 4. 工程发现（可复用）

1. `lceda-pro open --path` 必须传**正斜杠**路径；Windows 反斜杠会导致文档树加载失败（图页为空）。
2. 打开工程后原理图文档树**异步加载**，需轮询 `dmt_Schematic.getAllSchematicPagesInfo()` 至非空再调用图元 API。
3. 同一工程路径反复打开时 EDA 会缓存旧文档树，统一条件测试应使用一次性独立副本目录。
4. `ONLINE` 模式下 `mode switch --target half_offline` 返回 `MODE_SWITCH_LOCKED`，首次打开本地工程会自动降为 `HALF_OFFLINE`。

## 5. 边界

本矩阵验证的是「Agent 宿主在统一条件下调用 BoardCraft Skill 完成工程理解、修改与验收的可复现性」，不构成模型能力排名；不含投板前实物测试、板厂书面原件、钢网或样件实测。
