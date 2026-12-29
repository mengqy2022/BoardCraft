# 一键证据重放包（Codex 无法接手时的机器侧替代准备）

**结论**：`replay_result.json` = `PASS_REPLAY_ONLY`，26 artifacts / 9 证据 / 7 门禁 / 生产 HOLD 断言全通过；`probe_negative.py` 10/10（3 正对照 + 7 反例）。

## 产物

| 文件 | 用途 |
|---|---|
| `replay_all.py` | 只读一键复放：26 artifacts SHA 新鲜度、9 份关键证据、7 个门禁、生产 HOLD 断言 |
| `replay_result.json` | 机器可读结论（含每条命令、退出码、SHA 与错误） |
| `probe_negative.py` / `negative_probes.json` | 隔离临时夹具的 7 类篡改反例 + 3 项真实基线 |
| `REPLAY_GUIDE.md` | 给第二方/另一会话的一页纸：一条命令、环境要求、输出含义、边界 |

## 复放

```bash
"D:/software/FreeCAD 1.1/bin/python.exe" -B runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/replay_all.py
"D:/software/FreeCAD 1.1/bin/python.exe" -B runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/probe_negative.py
```

7 个门禁：规则门禁、V07 stage final、V09 六类门禁、preflight 契约门禁（均退出 0）；`--r2 --require-ready`（**必须退出 2**）；quality `--check`、electrical `--check`（退出 0）。

## 边界

只读重放，不跑 EDA、不测几何、不证明样机性能/仿真/合规，**不等于组织意义独立复核**，也不代决 ROADMAP 留给用户/第三方的独立复核替代方案（若明示接受「机器门禁 + 可重放证据」，需把决定写入 `HANDOFF.md` 与 `SOURCES.md`）。生产 HOLD、不排名、分差 null、preflight 四组未关闭均不变；本包不进入 P1 功能开发。
