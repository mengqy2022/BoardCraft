# 模型兼容性报告（最终交付）

> **口径时点**：2027-01-01（`HEAD=cad58ab`）。由 [model-compatibility/reports/compatibility-matrix.md](../../model-compatibility/reports/compatibility-matrix.md)、[e2e-summary.json](../../model-compatibility/reports/e2e-summary.json) 与 [model-compatibility-evidence.md](model-compatibility-evidence.md) 重编，不改写任何运行记录。

## 1. 模型兼容性矩阵

| 层次 | 腾讯 / 混元 | OpenAI / 未指明底层模型 | 判定依据 |
|---|---|---|---|
| **模型级（腾讯 `hy4.1-flash`，2027-01-01）** | PASS | PASS | 身份来自宿主运行时 `CODEBUDDY_CURRENT_MODEL_ID=hy4.1-flash`，16 字段记录 `status=PASS` 并附 `model_identity_attestation`；属宿主自证、非第三方盲测 |
| **模型级（历史表单混写轮次、OpenAI/Codex）** | `NOT_TESTED` | `NOT_TESTED` | 报名表单将厂商/声称模型与 Agent 产品混写，底层模型身份未核验，记 `UNVERIFIED_BY_HARNESS`，不得记 PASS |
| **宿主级**（WorkBuddy 宿主，统一条件 `model-compatibility-suite-v1`） | Case01 / Case02 / Case03 **PASS** | 同左（同一宿主实跑，不代表另一模型厂商） | 2026-12-30 三份 16 字段记录 `status=NOT_TESTED`，真实执行结果隔离在 `host_execution.host_status` |

## 2. 统一条件与三案例结果

条件：`1.0.0@ecb61df`、EDA `4.1.128.eafc08c8`、`HALF_OFFLINE`、Python 3.13、同一组 `cases/Case01–03.json` 提示词与 `expected/Case01–03.json` 验收标准、相同未修改输入工程与输入 SHA256。

| 案例 | 宿主级 | 核心实测 |
|---|---|---|
| Case01 工程理解 | **PASS** | 19 器件 / 102 引脚 / 15 已命名网 / 6 警告 / 0 error；明确标注取自保存证据而非本次在线 DRC |
| Case02 工程修改 | **PASS** | D 例独立副本 U6.7 由 `+3V3` 改 `GND`（原理图导线+标签、PCB 焊盘），删错接铜线、重铺铜补 GND 连线；销毁会话从磁盘重开核对原理图/PCB 均 `GND`、原理图 0 error、PCB DRC 0、飞线 0、原始输入哈希零变化 |
| Case03 闭环验收 | **PASS** | `pin_net_conflict=[]`、DRC 0、飞线 0、重开一致；3 项残余问题明示，`production_release=false` |

## 3. 复跑与更新方式

```bash
python -B model-compatibility/run_suite.py
```

若后续取得可核验底层模型标识与版本的宿主，先用 [attest_model_identity.py](../../model-compatibility/attest_model_identity.py) 采集路径 A 身份自证（见 [README.md](../../model-compatibility/README.md) 第 5 节与 [兼容性矩阵 §1.1](../../model-compatibility/reports/compatibility-matrix.md)），再复制 `model-compatibility/providers/provider-template.json` 填写真实厂商/模型/版本/宿主/接入协议，按同一套件补跑并以新日期新增 16 字段记录，再更新 [兼容性矩阵](../../model-compatibility/reports/compatibility-matrix.md) 与 [e2e-summary.json](../../model-compatibility/reports/e2e-summary.json)；**不得用宿主轮次反推或覆盖未核验模型的 `NOT_TESTED`**；已核验模型的 PASS 须附 `model_identity_attestation` 并声明非盲测局限。**当前 OpenAI/Codex 路径 A 自证暂不可行，维持 `NOT_TESTED`，日后有条件再进行。**

## 4. 口径同步

- [provenance.json](../../provenance.json) 保留表单原文并新增 `model_vendors_clarification`。
- [目标验收表](../赛事/目标验收表.md) G-10 已降级为「表单字段真实，模型级兼容性未验证」。
- [README.md](../../README.md) 第 10 节与 [README_EN.md](../../README_EN.md) 同步宿主级 PASS / 腾讯 `hy4.1-flash` 模型级 PASS（宿主自证）/ 其余 NOT_TESTED 三层口径。
