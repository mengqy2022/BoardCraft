# 2026-12-22 15:35 · 待提交 / 待推送清单（等待用户确认，尚未执行）

用户指令：「先列出要提交和推送的文件，我确认后再提交」。本文件只做清单与方案留证，**未执行任何 git add / commit / push**，工作区状态未改变。

## 仓库拓扑

| 仓库 | 分支 | 远端 | 状态 |
| --- | --- | --- | --- |
| `contest/BoardCraft`（嵌套独立仓库） | `main` @ `e5f52a5` | `origin` = https://github.com/mengqy2022/BoardCraft.git | `[origin/main: ahead 21]`，21 个本地提交未推送 |
| 工作区根 `D:/workplace/workplace_Embedded` | `main` @ `fad9918` | **无 remote** | 只能本地提交，不能推送 |

两个仓库的最后提交均为 2026-12-22 09:54（交接基线）。本会话此后产生的改动全部未提交。

## 一、待提交文件（BoardCraft，共 16 个）

### 提交 1（建议）：P0.3 门禁修复 + 自包含回归
| 文件 | 状态 | 规模 |
| --- | --- | --- |
| `tools/eda_cli.py` | M | +127 |
| `tools/gerber_consistency.py` | M | +398 |
| `tools/blue_teardrop_rebuild.py` | M | +246 |
| `tests/test_eda_cli.py` | M | ±3 |
| `tests/test_p03_gates.py` | ?? 新增 | 33 项反例回归 |
| `tests/fixtures/p03/PCB_A.epcb2` | ?? 新增 | 夹具 |
| `tests/fixtures/p03/PCB_B.epcb2` | ?? 新增 | 夹具 |
| `tests/fixtures/p03/PCB_PRE.epcb2` | ?? 新增 | 夹具 |
| `tests/fixtures/p03/PRJ_A.eprj3` | ?? 新增 | 夹具 |
| `tests/fixtures/p03/PRJ_B.eprj3` | ?? 新增 | 夹具 |
| `tests/fixtures/p03/first_pass_A.json` | ?? 新增 | 夹具 |
| `tests/fixtures/p03/first_pass_B.json` | ?? 新增 | 夹具 |
| `tests/fixtures/p03/B-bottom.GBL` | ?? 新增 | 夹具 |

已跟踪文件合计 `6 files changed, 742 insertions(+), 71 deletions(-)`；夹具约 3.3 MB。

### 提交 2（建议）：文档同步（P0.3 第二方复核 + V07/V09 阻断口径）
| 文件 | 状态 | 规模 |
| --- | --- | --- |
| `CHANGELOG.md` | M | +37 |
| `docs/ROADMAP.md` | M | ±2 |

## 二、待提交文件（工作区根，共 2 个）

| 文件 | 状态 | 规模 |
| --- | --- | --- |
| `HANDOFF.md` | M | +42 |
| `.workbuddy/memory/2026-12-22.md` | M | +37 |

按工作区约定「每次工作做好记录、方便 Codex 交接」，这两项应提交。根仓库无 remote，**不能推送**；根仓库历史上只跟踪 `HANDOFF.md` 与 `.workbuddy/memory/*.md`，从不跟踪 `runs/`、`contest/`、`notes/`。

## 三、待推送提交（仅 BoardCraft，`git push origin main`）

`origin/main..HEAD` 共 **21 个**已有本地提交（本次不需重新提交，直接推送）：

```
e5f52a5 Hand off P0.3 acceptance regressions and distinguish host-specific CLI startup results
e0308de docs: 澄清 easyeda-cli 运行模式口径(3种mode+4个正交维度, 纠正半离线前提)
77d3367 feat: P0-Pulse-R2-BLUE P0.1/P0.2 完成 (候选26真实EDA验收, 回交Codex)
0924fa0 feat: P0-Pulse-R2-BLUE 只读候选生成与离线对照 (CLI 阻断, status=blocked)
6fc5380 Hand off the same-project Pulse R2 routing experiment to WorkBuddy
abd71ee Assess PCB layout and routing quality with evidence coverage, vetoes and controlled comparisons
ca29981 Review native JLCEDA projects with device models and Gerber-backed ground checks
245ddf7 Screen STM32 crystal load, regulator heat and shared supply paths in the offline review
92ab883 Revise STM32 board decoupling and crystal routing with verified native handoff
801713b Deliver editable JLCEDA projects and verify cross-board rules against CLI trials
4760bb5 Keep native evidence byte-exact and stabilize the policy JSON digest across checkouts
d40743c Add an offline interactive fault lab, recorded walkthrough and reproducible review package
d5201fd Replay six isolated Pulse faults with original pin, pad and copper checks
f8a6b69 Test the isolated Pulse package in CI and list missing drawing profiles on full-board checks
2fa08e2 Compare Pulse revisions in the offline viewer, walkthrough and portable review package
4562efc Revise Pulse in an independent JLCEDA R2 project and verify drawing, purchase and CAM evidence
8d9f2ab Close a privately launched CLI server without affecting existing editor sessions
8cd3af1 Preserve the audited reference bytes in downloads and automate clean checkout checks
a51d50b Show drawing overlays, decoupling paths and sensor faults in the Pulse walkthrough
d85fc54 Verify Pulse device identity and live CLI results and flag four unresolved fabrication checks
10b7583 Add original Pulse R1 hardware, two-stage design checks and offline review viewer
```

推送后 `origin/main` 从 `5f3044e` 前进到新 HEAD（21 + 上面 2 笔新提交 = 23 笔）。

## 四、明确不纳入本轮提交（需你另行决定）

1. **BoardCraft 7 个中文名 evidence JSON**（`examples/E_STM32G474RET6/evidence/`）：
   `原理图网表_最终_raw.json`、`最终PCB核验.json`、`最终原理图核验.json`、`规则清单_final.json`、`规则清单_schematic.json`、`规则路由inventory.json`、`规则路由快照.json`。
   时间戳均为 2026-12-16，属实例 E 历史产物，非本轮（12-22）P0.3 改动；虽被仓库内 `PCB_DRC卡点诊断报告.md`、`网名修复与规则固化报告.md`、`references/cert-exam-rules.md`、`repro_codex/checks.py` 引用，但一直未跟踪。建议单独一笔历史证据补交，不混入 P0.3 提交。
2. **根仓库大量未跟踪目录**：`contest/`（嵌套独立仓库）、`runs/`（本轮证据 `second-party-20261222-1517`、`20261222-1522-live-v07-v09` 及历史运行目录，合计约 675 KB 的本轮证据）、`notes/`、`.workbuddy/tmp_eda/`、`.workbuddy/memory/` 下历史日志（11-23 ~ 12-16）、`projects/RGBboard_PCB2_diagnosis_20261123/`、`projects/STM32F103C8T6_MinSys_R1/`、2 个 `.miora`。根仓库历史从不纳入这些目录，按既有习惯不提交。
3. **两处 staged 区均为空**，无隐藏的暂存内容。

## 五、待确认事项

- 是否按「提交 1 + 提交 2（BoardCraft）、根仓库 1 笔、推送 21 笔」执行？
- 7 个历史 evidence JSON 是否一并补交？
- 推送目标确认 `origin/main`（`github.com/mengqy2022/BoardCraft.git`）；根仓库无 remote 不推送。

## 五之二、执行结果（用户确认「全部执行」+「不纳入」后）

- BoardCraft：`b432942`（门禁修复 + 回归 + 8 fixtures，13 文件）、`ae5349e`（文档同步 2 文件）；收尾口径同步 `9413a8c`。
- 工作区根：`e300ef9`（HANDOFF + 当日日志）、收尾 `9a894fa`。
- 推送两次均成功：`5f3044e..ae5349e`（23 笔）、`ae5349e..9413a8c`（1 笔）。最终 `origin/main` = `main` = `9413a8c`，无 ahead。
- 7 个中文名 evidence JSON 保持 `??` 未跟踪，按确认未纳入；根仓库 `runs/`、`contest/`、`notes/` 等未跟踪目录按既有习惯未入库。两仓库暂存区为空、无已修改未提交文件。
- 本节为事后补记，上文「尚未执行」描述的是清单生成时刻的状态，按「只追加不重写历史」保留。

## 六、边界声明

生产 HOLD、不排名、分差 null；候选 26、原版、工具源码、全局 Skill、安全策略均未改；CLI live 仍被 `WMIC.exe` Program Blacklist 阻断；V07/V09 仍 BLOCKED；`counts_collision` 结构性残留未修。本轮**未提交、未推送**。
