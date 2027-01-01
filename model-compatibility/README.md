# 模型兼容性与统一条件 E2E 测试框架

对应总提示词 Phase 6（模型接入和兼容性体系）。本目录只记录**真实执行**的结果，不用厂商宣传、模型名称、宿主名称或 API 文档推断兼容性。

## 1. 分层口径（硬性）

| 层次 | 含义 | 禁止混写 |
|---|---|---|
| `provider` | 模型厂商（如腾讯、OpenAI） | 不等于 Agent 产品 |
| `model` / `model_version` | 底层模型名称与版本快照 | 禁止填 `WorkBuddy` / `Codex` / `Claude Code` 等宿主或产品名 |
| `agent_host` / `agent_host_version` | Agent 宿主及版本 | 不等于底层模型 |
| `agent_product` | Agent 产品名称 | 单独字段 |
| `skill_integration` | BoardCraft Skill 接入方式 | — |
| `tool_call_protocol` | 工具调用协议 | — |

`provenance.json` 的 `submitted_fields.model_vendors` 保留报名表单原文（历史实填），其分层解释以 [providers/](providers/) 和 [reports/compatibility-matrix.md](reports/compatibility-matrix.md) 为准。

## 2. 目录结构

- `schema/run-record.schema.json`：Phase 6 §8.1 规定的 **16 个必需字段**及 `status` 枚举。
- `providers/`：每个厂商独立配置；`provider-template.json` 为新增模板。
- `cases/`：Case01（工程理解）、Case02（工程修改）、Case03（闭环验收）的输入工程、统一提示词与验收标准。
- `expected/`：三案例可机器判定的预期结果。
- `runs/`：每次真实运行的 16 字段记录、运行日志 `logs/` 与工程输出 `outputs/`。
- `reports/`：模型级兼容性矩阵与 E2E 汇总。

## 3. 统一测试条件（Phase 6 §8.2）

所有模型必须使用同一 BoardCraft 版本、同一测试工程、同一组提示词、同一组验收条件、同一 EDA 环境、同一工具版本、同一测试案例。本套件的锁定基线：

| 项 | 锁定值 |
|---|---|
| `boardcraft_version` | `1.0.0@ecb61df`（参赛版；被测 Python 工具代码自该提交后未改动） |
| `eda_version` | `JLCEDA Pro 4.1.128.eafc08c8` |
| `cli_version` | `4.1.128.eafc08c8`（`lceda-pro doctor` 的 `bridgeVersion`） |
| Python / 依赖 | `3.13.14`；`PIL 12.2.0`、`shapely 2.2.0`、`scipy 1.17.1` |
| `test_suite` | `model-compatibility-suite-v1` |
| 输入哈希算法 | 对输入工程目录内所有普通文件按相对路径排序，逐文件计算 SHA256，再对 `"<posix_relpath>\t<hex>\n"` 拼接串计算 SHA256；输出 64 位小写十六进制 |

## 4. 状态纪律（Phase 6 §8.4）

- `NOT_TESTED`：未实际调用的模型；或无法核验底层模型身份时，模型级一律此项。
- `FAILED`：调用失败或执行异常。
- `PARTIAL`：部分完成统一测试（如只完成理解与计划，未完成实机修改与重开核对）。
- `PASS`：仅当完整通过统一测试、且 `provider`/`model`/`model_version` 可核验时允许。宿主运行时直接注入模型标识（如 `CODEBUDDY_CURRENT_MODEL_ID=hy4.1-flash`）时可按统一条件执行并标 `PASS`，但必须在 16 字段记录附 `model_identity_attestation`，明确宿主自证、非第三方盲测；不得据此推断其他模型或历史轮次。

宿主级真实执行记录在 `host_execution` 元数据中，与模型级 `status` **严格隔离**，不得用于推断模型能力。

## 5. 如何新增一次模型运行

1. **先做路径 A 身份自证**：在目标宿主内运行 [attest_model_identity.py](attest_model_identity.py)，只读采集运行时环境变量、`~/.codex/config.toml` 与可选调用日志中的 `model` 字段，按来源强度输出 `model_identity_attestation`（`harness-log` > `runtime-env` > `config-declared` > `user-declared` > `unverified`）。脚本拒绝把 `Codex`/`WorkBuddy` 等产品名当模型，不输出密钥类变量，**只证明身份、不生成 PASS 记录**：

   ```bash
   python -B model-compatibility/attest_model_identity.py --self-test
   python -B model-compatibility/attest_model_identity.py --provider OpenAI --model-version <VERSION> --out <path.json>
   python -B model-compatibility/attest_model_identity.py --provider OpenAI --model-version <VERSION> --evidence-log <harness.log> --out <path.json>
   ```

   输出 `attestation_status=IDENTITY_VERIFIED` 且 `model_identity_verified=true` 才可继续；静态 `config.toml` 声明可能被 `--model` 覆盖，属 `config-declared self-report`。在 WorkBuddy 宿主下运行时脚本会主动标 `UNVERIFIED`，防止跨宿主误用。
2. 在 `providers/` 建立该厂商独立配置，填写可核验的模型标识与版本，将 `model_identity_verified` 置 `true`。
3. 使用 `cases/` 中完全相同的输入工程与提示词，在锁定环境下逐案例执行。
4. 按 `schema/run-record.schema.json` 的 16 字段生成 `runs/CaseXX-<provider>-<date>.json`，日志放 `runs/logs/`，工程输出放 `runs/outputs/`。
5. 更新 `reports/compatibility-matrix.md` 与 `reports/e2e-summary.json`；未跑的格子保持 `NOT_TESTED`。

## 6. 边界

本框架验证的是「Agent 在统一条件下调用 BoardCraft Skill 完成工程理解／修改／验收的可复现性」，不包含投板前实物测试、板厂书面原件、钢网或样件实测。
