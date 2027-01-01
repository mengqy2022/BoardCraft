# unit 层（契约分类）

本目录不复制或移动测试文件；`tests/classification.json` 是唯一分类事实源，由 `tools/selfcheck.py` 读取执行。

**判据**：纯离线、单模块或纯函数逻辑，不读归档大体量工程、不启动 EDA、不依赖模型服务。

**归类文件**（9 个 / 122 项；公开仓全部 PASS）：

| 文件 | 用例数 | 依赖 |
|---|---:|---|
| `../test_check_v09_review.py` | 3 | `tools/check_v09_review.py` |
| `../test_design_capabilities.py` | 19 | `tools/design_checks.py` |
| `../test_eda_cli.py` | 7 | `tools/eda_cli.py`（离线协议校验） |
| `../test_eda_driver.py` | 16 | `tools/eda_driver.py`、`tools/eda_cli.py`（离线会话判据） |
| `../test_p03_gates.py` | 43 | `tools/contest_pins.py`、`tools/eda_cli.py` |
| `../test_part_discover.py` | 9 | `tools/part_discover.py`（实机库查询 `NOT_EXECUTED`） |
| `../test_pcb_stage.py` | 1 | `tests/check_pcb_stage.py` |
| `../test_route_rules.py` | 10 | `tests/route_rules.py` |
| `../test_rule_map.py` | 14 | `tools/rule_map.py`、`profiles/rule_check_map.json` |

**执行**：`python -B tools/selfcheck.py`（第 2 项单元测试）或与 CI 等价的显式模块命令，见 [README.md](../../README.md#1-快速开始--复现说明)。不移动文件的原因见 [classification.json](../classification.json) 的 `rationale`。
