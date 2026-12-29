# 「需现实依据延后到正式测试」只读口径记录

用户明示 2026-12-23 22:06：**跳过需要现实依据的内容，正式测试时再提供。** 本目录把这条口径固化成可复放的只读记录，避免后续会话把「投板/排名线的证据门槛」误当成「开发线的当下任务」。

## 一句话边界

开发阶段不填、不催、不代签需现实依据的判据；**接口占位符与机器门禁一律不放宽**。

| 线 | 状态 | 需现实依据的判据 |
| --- | --- | --- |
| 开发线 | `READY_FOR_OFFLINE_DEVELOPMENT` | 延后（`DEFERRED_TO_FORMAL_TEST`），槽位保持 `null` / 占位符 |
| 投板 / 排名线 | `BLOCKED` | 正式测试时由责任方提供，全齐且 `--require-ready` 退出 0 才可谈放行 |

## 文件与复放

| 文件 | 内容 |
| --- | --- |
| `deferred_to_formal_test.py` | 只读构建 + 全链 SHA 绑定校验 + 隔离副本自测探针 |
| `deferred_to_formal_test.json` | 13 项延后清单、5 项未延后清单、两条线口径、9 份绑定 SHA、9 份可并行发出的作业单 |
| `deferred_probes.json` | 11/11 PASS（含篡改 PCB / 契约 / 骨架 / preflight / readiness、缺作业单等负例） |

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
D="runs/P0-Pulse-R2-BLUE/20261223-2207-deferred-to-formal-test"
"$PY" -B "$D/deferred_to_formal_test.py" --self-test   # 11/11 PASS
"$PY" -B "$D/deferred_to_formal_test.py"               # 只读核验，输出 deferred_to_formal_test.json
```

## 延后与未延后

- **延后（13 项）**：A1 板厂能力原件、A3-1 激励 / A3-2 端口 / A3-3 边界的来源数值、A3-4 容差责任人确认、5 槽原件与 attestation、C1b 厂家逐点数据、阶段 C 实测/DFM/EMC-热、B 组 waive 决策。每项均记 `owner`、`current_state`、`restore_when` 与对应作业单路径。
- **未延后（5 项）**：接口契约与 `<REQUIRED_A1_*>` / `<REQUIRED_A3_*>` 占位符、机器门禁（`validate_solve_result`、`validate_stage_c_result`、`p1_2_stage_gate`、`replay_all`、472/472、`--require-ready` 退出 2）、生产 HOLD、已完成的离线开发线成果、禁止捷径清单。
- **可并行发出（不要求回填）**：`inbox/requests/` 下 6 份 + 阶段 C `requests/` 下 3 份作业单，现在即可发给外部责任方启动长周期准备；A3-1/A3-2 属设计侧本地信息，暂不回填证据链。

## 边界

本记录纯只读：不写证据/契约/preflight/生产字段、不填 A3 值、不代签 attestation、不发送作业单。方案③（`OPTION_3_ACCEPT_MACHINE_GATE`）仅替代复核主体独立性，不替代任何现实依据。当前 `ABC_NOT_ADMITTED`（10 项阻断）、契约 `bb922d51…`、preflight `63707777…`、PCB `0343af42…`、6/2/8、生产 HOLD、不排名、分差 null、`--require-ready` 退出 2 均不变。
