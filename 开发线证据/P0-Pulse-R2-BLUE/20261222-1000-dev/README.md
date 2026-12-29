# P0.3-Pulse-R2-BLUE · 自动验收可靠性与反例验证 · 回交 Codex

2026-12-22 · WorkBuddy 开发完成。保留候选 26、原版与旧运行目录只读；未重新布线；
未降低任何检查门槛。生产 HOLD，不排名、不放行。

## 单一判定数据入口

- [`result.json`](result.json) — 状态 `ready_for_review`，`ranking_blockers` 非空（3 项），
  `delta.score_points=null`、`ranking=null`、`production_release=false`。
- [`report.html`](report.html) / [`report.md`](report.md) — 由同一份判定数据生成。
- [`build_report.py`](build_report.py) — 单一判定数据的生成脚本，可复跑。
- [`blue_return_review.md`](blue_return_review.md) — P0.3-09 BLUE 回流逐段说明与边界。

## 修复前 / 修复后反例对照

- [`probes/before.json`](probes/before.json) — 修复前误通过基线（ contemporaneous，
  与 Codex `gate-probes.json` 独立记录一致）。
- [`probes/after.json`](probes/after.json) — 修复后判定。
- [`probes/reproduce.py`](probes/reproduce.py) — 临时副本反例复现脚本（只读原版）。

## 三个优先问题（已修复）

1. **错版 DRC 证据**：`tools/blue_teardrop_rebuild.py` 新增 `p03-first-pass-v1`
   绑定记录（工程名/owner_uuid、PCB 文档 UUID、输入 PCB SHA-256、CLI 版本、
   阶段、UTC）与 `bind` 子命令；`rebuild` 只接受绑定且干净的首检。A 首检用于 B
   以 `pcb_sha_mismatch` 被拒；失败信封、缺 drc、未算完飞线、真实 DRC 均拒绝且不产
   出文件；干净绑定记录在加泪滴前副本上生成 5 个 BLUE 泪滴。
2. **Gerber 过孔漏检**：`tools/gerber_consistency.py` 改为解析 Pad/Via/Track/Copper
   分段，逐坐标+孔径核对 48 个过孔并另对钻孔文件，逐线段+线宽核对 26 条底铜线，
   保留铜区 G36/G37 配对。删闪光/平移孔/改线宽/断中段四类反例全部检出，真实
   候选 26 仍 `pass_gate=true`。
3. **CLI 空返回值放行**：`tools/eda_cli.py` 按命令类型声明返回结构，空 value、
   缺/非整数计数、内部失败、输入路径不符、非零退出码全部拒绝；合法 Electron 日志
   前缀仍可读；缺项不再默认为 0。

## 十项任务状态

见 `result.json` 的 `gates`。1–9 已实现/验证；10 的真实 A/B 终检因宿主安全策略
阻断标 BLOCKED（详见下）。

## 验证

- 规则门禁 PASS；`python -B -m unittest discover -s tests -p "test_*.py"` **209/209 绿**
  （新增 `tests/test_p03_gates.py` 21 项）；`quality.py --check`、`electrical.py --check` 均 PASS。
- CLI 预检 `engineering/notes/workbuddy-p03/check_cli.py` PASS（版本 4.1.128.eafc08c8、
  Python 3.14.0、四文件摘要、原生格式、`doctor.connected=false`）。
- CLI live `check_cli.py --live` **BLOCKED**：`WMIC.exe` 被宿主 Program Blacklist 拦截，
  `open --headless` 退出码 3。按约束未重试、未绕过、未改安全策略、未关闭用户 EDA 窗口。
  Codex 端 09:52 的真实 CLI 证据仍在 `../p03-cli-20261222T015151428691Z/`。

## 未验证项 / 边界

- V07 装配净空/物料依据、V09 的 PI/SI/EMC/thermal/FAB 仍 pending。
- BLUE 近端回流与 EMC 未做场求解；五路供电脚直流网格不能代替信号回流结论。
- 未确认共同制造条件 → 不计算分差、不排名、不放行生产。
