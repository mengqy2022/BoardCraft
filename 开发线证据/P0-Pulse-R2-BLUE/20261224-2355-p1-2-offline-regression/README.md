# P1-2 开发线 · 全量离线回归

**判定**：`OFFLINE_REGRESSION_PASS_NOT_EVIDENCE`，**44/44 PASS**，证据清单 474 份 SHA 前后漂移 **0**。
**性质**：开发线离线回归；不改冻结判据、不代签、不产出场量、不放宽生产门禁。

## 复放

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
"$PY" -B "D:/workplace/workplace_Embedded/runs/P0-Pulse-R2-BLUE/20261224-2355-p1-2-offline-regression/offline_regression.py"
```

环境：Python 3.11.14 / shapely 2.2.0 / scipy 1.16.3 / Pillow 12.3.0；每条命令独立子进程，`expect_exit=2` 专门校验 `--require-ready` 生产 HOLD。

## 分组结果（44/44）

| 组 | 数量 | 内容 |
| --- | --- | --- |
| CI | 16/16 | 244 项单测 + `project_gate` 双目录重算 + `pulse_preflight` R1/R2 校验与 HOLD 退出 2 + `build_review` / `pulse_lab` / `transfer` / `b_revision` / `b_electrical` / `electrical` / `quality` / `judge_demo` |
| GATE | 6/6 | 证据包 `474/474` + `--self-test` 6/6、`p1_readiness` 11/11 与 `dev=READY_FOR_OFFLINE_DEVELOPMENT \| release=BLOCKED`、`replay_all` `PASS_REPLAY_ONLY`、负例 10/10 |
| ABC | 11/11 | A2 冻结 SHA `833c285a…` 校验 + 骨架 21/21、网格 19/19、C 计划 28/28、总准入 17/17、SIF 14/14、延后 11/11、B 执行器 26/26、C 成果包 48/48、正式回填 9/9、A 输入 27/27 |
| DEV | 11/11 | CAM 0.60 9/9、阶段 A 清单 23/23、典型参数 17/17、假设演练 19/19、两档收敛 27/27、A2 拓扑 26/26、U2 反例 16/16、参数化 SIF 14/14、阶段 B/C 硬化 20/20、A2 缺口区间 23/23、缝合过孔敏感性 30/30 |

## 回归抓出并修复的真实问题

1. **两处离线展示证据 stale**（0.60 槽合入后未同步）：`build_review.py --check` 报 `Stale project-gate.json fields`（`final.report_sha256` / `layout.report_sha256` / `routing.inventory_sha256` 三字段旧值）；`pulse_lab.py --check` 与单测 `test_disallow_stale_or_wrong_reason` 报 `Lab evidence is stale`（`review/lab-data.js` 的 `baseline` 仍是 `0ee4813d…`）。按官方写回工具刷新 `examples/F_Pulse_R2/evidence/project-gate.json`、`review/data.js`、`review/lab-data.js` 至当前冻结 PCB `ad55990d…`，刷新证据清单后 474/474 与 244 单测全绿。
2. **回归脚本陷阱**：`stage_a_geometry.py --self-test` 会先重算并写回真实 `stage_a_geometry.json`（含 `now()` utc 与 Windows CRLF），把冻结 SHA `833c285a…` 改为 `c42c4d99…`，连带 10 项绑定链失败。已按 CRLF + 原 utc `2026-12-23T03:39:16+00:00` **精确还原原件**（SHA 实测 `833c285a144c14e354afa265f8cf4c897ce3f89e7cc687da8183fef94476b673`），并将回归中该条改为「只读核对冻结 SHA」，不再调用写回脚本。
3. **一处过时自测断言**：`check_formal_backfill_readiness.py` 仍假设「5 槽全空、无 attestation」，与 U1 已合法入槽不符，3 项自测失败；按 U1 入槽后的实际状态修正断言为「U1 已签署、U2/3/4/5 未签署」，保留 U2 blocked 与全部放行判据，`9/9 PASS`。

## 红线

- 未改契约、`preflight.json`、5 槽证据、阶段 A/B/C 落盘证据与判据、候选 26 PCB、主线 CAM 归档与 `cam.json`；未代签、未写 `solve_result.json`、未调 `validate_solve_result` 关闭判据。
- U2 `blocked`、waive ≠ closed、生产 HOLD、不排名、分差 null、`ABC_NOT_ADMITTED` 10 项阻断、`--require-ready` 退出 2、未提交未推送，全部不变。
- 证据清单 474 份 SHA 回归前后零漂移；本回归为离线健康证明，**不是** BLUE 回流证据、DFM 批准或投板放行。
