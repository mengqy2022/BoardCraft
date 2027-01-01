# agent_e2e 层（统一条件端到端）

**判据**：需真实 EDA CLI 与统一条件宿主执行的端到端闭环。实现不复制，入口为 [run_agent_e2e.py](run_agent_e2e.py) → [model-compatibility/run_suite.py](../../model-compatibility/run_suite.py)。

| 案例 | 宿主级 | 模型级 | 证据 |
|---|---|---|---|
| Case01 工程理解 | PASS | `NOT_TESTED` | `model-compatibility/runs/Case01-host-20261230.json` |
| Case02 工程修改 | PASS | `NOT_TESTED` | `model-compatibility/runs/Case02-host-20261230.json` |
| Case03 闭环验收 | PASS | `NOT_TESTED` | `model-compatibility/runs/Case03-host-20261230.json` |

**执行条件**：Windows 桌面已连接 `lceda-pro` 桥接、EDA `4.1.128.eafc08c8`、`HALF_OFFLINE`，一次性独立副本目录（避免文档树缓存）；执行 `python -B tests/agent_e2e/run_agent_e2e.py`。

**模型级纪律**：`provider` / `model` / `model_version` 无法由宿主反推核验时，16 字段记录 `status=NOT_TESTED`，真实执行结果隔离在 `host_execution.host_status`；宿主运行时注入可核验模型标识（如 `CODEBUDDY_CURRENT_MODEL_ID=hy4.1-flash`）并按统一条件完整通过时，可标模型级 `PASS` 并附 `model_identity_attestation`（宿主自证、非第三方盲测）。禁止按宿主轮次或宣传资料推测模型能力。口径见 [兼容性矩阵](../../model-compatibility/reports/compatibility-matrix.md)。
