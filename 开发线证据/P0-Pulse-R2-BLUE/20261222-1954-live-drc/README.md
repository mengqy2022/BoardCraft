# P0.3 · 选 A 后在已连接环境复跑 live DRC

- 时间：2026-12-22 19:53–19:55 GMT+8。
- 使用：boardcraft v3.0.2；本次适用 PCB-V08 双门槛、P0.3 第 10 项 A/B 验收前置、V07/V09 阶段边界。
- 用户选择路径 A：手动启动一次 GUI 客户端，不修改任何安全策略。
- 结果：**CLI live 已连通，真实 CLI 首检/live DRC 复跑通过**；但本轮属单板连通性复测，**不替代 P0.3 第 10 项 A/B 终检**；V07/V09 对候选 26 当前修订仍 BLOCKED。生产 HOLD、不排名。

## 一、路径 A 生效证据

```text
lceda-pro doctor
{"ok":true,"value":{"endpoint":"JLCEDAPro77507ed2","connected":true,
 "bridgeVersion":"4.1.128.eafc08c8","versionMatch":true,"resultChannel":true}}
```

`EA(endpoint)` 直接成功 → 不进入 `bootstrap()` → `WMIC.exe` 零调用，宿主 Program Blacklist 不再成为触发条件。未重试 `activate`/`mode query`，未换 shell/脚本，未改 EDA 安装文件或沙箱配置。根因链见上一节日志与 `contest/BoardCraft/handoff/CLI运行模式口径.md`。

## 二、执行的命令与结果

| 命令 | 结果 |
|---|---|
| `python -B engineering/notes/workbuddy-p03/check_cli.py` | PASS：`JLCEDA Pro 4.1.128.eafc08c8` / Python 3.14.0 / `doctor.connected=True` / 四文件摘要 / 原生格式 |
| `python -B engineering/notes/workbuddy-p03/check_cli.py --live` | PASS：`C26 verified on a temporary copy. Production HOLD.` |
| `PYTHONPATH=E:/Temp/BoardCraftGeometry python -B tools/quality.py --check` | PASS：五份归档复算，production HOLD |
| `PYTHONPATH=E:/Temp/BoardCraftGeometry python -B tools/electrical.py --check` | PASS：140 pins / 5 bypass / 5 paths，HOLD |
| `check_pcb_stage.py ...stage-final.json --pcb <B_c26>/pcb/PCB1.epcb2 --stage final` | BLOCKED：`pcb artifact must be the current source passed with --pcb`（只读复现） |

`--check` 两项首次因未带 `PYTHONPATH` 报 `ModuleNotFoundError: shapely`，补齐依赖路径后通过，非回归。

## 三、本轮真实 CLI 证据（新目录，未复用历史）

输出目录：`runs/P0-Pulse-R2-BLUE/p03-cli-20261222T115413477580Z/`

| 文件 | 说明 |
|---|---|
| `cli.json` | 原生 CLI 记录：`sch`/`pcb` 网表、DRC、飞线、lines/via、method、UTC、tool、`gbl_sha256` |
| `quality.json` | 单板质量报告（含 `boards[0].cli` 判定与 `stats`） |
| `Gerber_BottomLayer.GBL` | 本轮导出的底铜 Gerber（37,699 B） |
| `index.html` | 可复核页面 |

关键判定（直接读取 `cli.json` 与 `quality.json`）：

- `method`: `CLI copy / rebuildAllCopperRegions / check(true,false,true) / getRatlines`
- `utc`: `2026-12-22T11:54:39.015630+00:00`（= 19:54:39 GMT+8）；`tool`: `JLCEDA Pro 4.1.128.eafc08c8`
- `sch.drc = []`、`pcb.drc = []`、`pcb.rat = {items:[], hasMore:false, total:0}` → **原理图错误 0、PCB 报错 0、飞线 0**
- `sch.pins == pcb.pins`（36 器件 UID/逐脚网表逐项一致），`stats.pins = 140`、`nets = 22`、`lines = 199`、`vias = 48`
- `sources` 四文件 SHA-256 与 `engineering/notes/workbuddy-p03/cli-profile.json` **完全一致**（候选 26 身份绑定，`pcb/PCB1.epcb2 = 0343af42…`）
- `gbl_sha256 = 6fcb24af23214f1fd9f3a8287f7ae1ccc0bd6e64e1fb2f50a819d7c06c7bcebc`
- `quality.json` 的 `boards[0].cli`: `{pcb:0, rat:0, errors:0, warnings:[]}`；51/51 点、coverage 51.0%、veto []、production HOLD

会话清理：`session list` 显示自建 headless 会话 `origin:cli, status:closed`（已 `--destroy`），用户窗口 `origin:user, status:alive` 未动；因开始时 `doctor.connected=true`（`idle_before=false`），按流程未调用 `stop`，未关闭用户会话。

## 四、范围与边界（不能越界陈述）

- 本轮是 `electrical.sample()` → `live_pulse.inspect_copy()` 的**单板连通性复测**：临时副本上重铺铜、`pcb_Drc.check(true,false,true)`、算飞线、导出底铜 GBL。按 `engineering/notes/workbuddy-p03/README.md` 口径，**不能替代 P0.3 的 A/B 验收**，也没有执行首检绑定、适用泪滴、重铺、保存、关闭重开、终检的完整链路。
- **V07**：只读复现候选 26 的 stage-final 门禁仍 BLOCKED（`pcb artifact must be the current source passed with --pcb`）；现有阶段记录绑定的是原始 F R2 修订，不是 `B_c26/pcb/PCB1.epcb2`。逐器件装配净空、逐电源脚物料/有效容量/稳定性依据仍无当前修订证据。
- **V09**：PI/SI/EMC/THERMAL/FAB 六类当前修订证据、live DRC 的 A/B 对照、BLUE 近端回流/EMC 场求解、共同制造条件与分差仍 pending；离线 quality/electrical 仅为设计数据复核。
- 上一轮 `counts_collision` 契约升级后，**历史未 seal 的首检捕获不再可用**；A/B 终检须重跑 CLI 首检并由 `tools/first_pass_probe.py` seal。
- 生产 HOLD、不排名、分差 null；`ranking_blockers` 非空、`pulse_preflight --require-ready` 四组未关闭；材料归属授权确认与 `SOURCES.md` 声明澄清仍为独立决策项；组织意义上的跨主体独立复核仍缺位。
- 本轮未改工具源码、候选 26、原版、全局 Skill、安全策略；**未提交、未推送**。

## 五、下一步

1. 在已连接环境重跑 P0.3 第 10 项 A/B 终检完整链路（首检并 seal → 适用泪滴 → 重铺 → 保存 → 关闭重开 → 终检），保留 140 逻辑脚/UID、飞线与 GBL 记录。
2. 为候选 26 新建绑定其当前 PCB 的 V07 stage 记录，补逐器件装配与逐电源脚依据；补齐 V09 六类当前修订证据。
3. 证据齐全后再谈分差、排名与 P1；在此之前生产 HOLD。仍需 Codex/第三方组织意义上的独立复核。
