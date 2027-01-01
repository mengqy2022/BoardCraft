# 使用说明与核心案例复现

> **口径时点**：2027-01-01（`HEAD=cad58ab`）。本文汇总 [README.md](../README.md)、[SKILL.md](../SKILL.md)、[评审指南](评审指南.md) 与三核心案例 README；只列在公开仓实测 rc=0 的命令，归档依赖项明示 `NOT_EXECUTED`。

## 1. 标准调用流程

1. 声明版本与本次适用规则/阶段，先读 [能力边界与功能状态](能力边界与功能状态.md) 与 [SKILL.md](../SKILL.md)。
2. 按任务路由读取 `references/` 对应参考，规则清单见 `profiles/catalog.json`。
3. 离线检查与证据复算：`python -B tools/boardcraft.py check --coverage`、`python -B tools/selfcheck.py`。
4. 需要实机操作时，经 `tools/boardcraft.py doctor` 确认 CLI，再在**独立副本**上执行 EDA 会话、DRC 与保存，销毁会话后从磁盘重开核对。
5. 返回变更摘要、核验结果、未验证项与证据路径；历史通过结论只对应历史修订，不跨工程外推。

## 2. 三核心案例复现入口

| 案例 | 公开仓 README | 目标 |
|---|---|---|
| 主案例 · STM32F103 最小系统 | [examples/B_STM32_MinSys/README.md](../examples/B_STM32_MinSys/README.md) | 读取工程、理解原理图、识别关键电气问题并形成完整验收证据 |
| 负例 · D 系列错网 | [examples/D_0_20mA/README.md](../examples/D_0_20mA/README.md) | 证明工具能发现 DRC 0 / 飞线 0 下的电气语义错误（U6.7 错接 `+3V3`）；**原样 D 严禁上电** |
| 进阶 · Pulse R2 | [examples/F_Pulse_R2/README.md](../examples/F_Pulse_R2/README.md) | 证明工具与规则可迁移到复杂工程 |

三案例的统一条件 E2E 一键复跑：`python -B model-compatibility/run_suite.py`（宿主级 Case01–03 实测 3/3 PASS；腾讯 `hy4.1-flash` 模型级 3/3 PASS，宿主注入标识、非第三方盲测；OpenAI/Codex 仍 `NOT_TESTED`）。

## 3. 常用命令

```bash
python -B tools/boardcraft.py doctor                       # 环境自检
python -B tools/boardcraft.py check --coverage             # 86 条规则映射与机械判据
python -B tools/selfcheck.py                               # 八项统一自检（8/8 PASS）
python -B tools/electrical.py --check                      # 电气离线复算
python -B tools/transfer.py --check                        # 跨板线宽对照
python -B tools/pulse_preflight.py --r2 --check            # Pulse R2 预检
python -B model-compatibility/run_suite.py                 # 统一条件 E2E（需 HALF_OFFLINE EDA CLI）
```

7 条核心能力、技术架构与多宿主安装见 [README.md](../README.md) 第 6–8 节；工具分层索引见 [tools/README.md](../tools/README.md)；离线测试案例见 [离线测试案例](离线测试案例.md)。

## 4. 结果解释

- 检查器输出 `blocked` / `NOT_EXECUTED` 表示缺证据或未执行，**不是通过**；不以 DRC 零错误代替阶段验收或电气语义正确。
- E2E 记录的 `host_execution.host_status` 仅代表宿主级执行结果；模型级 `status=PASS` 仅在宿主注入可核验模型标识、按统一条件完整通过并附 `model_identity_attestation` 时允许；未核验一律 `NOT_TESTED`，禁止按宿主轮次改标 PASS。
- `production_release` 恒为 `false`；静态设计检查不替代 SI/PI/EMC、载流温升、制造放行或实物测试。
