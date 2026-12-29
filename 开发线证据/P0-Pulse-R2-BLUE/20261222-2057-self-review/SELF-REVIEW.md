# 自行复核报告 · 候选 26 V07/V09 证据包与下一阶段建议

**结论先说：证据包数据本身经得起复算，26/27 项独立检查通过；但这是"自己查自己"，不是组织意义上的独立复核。发现 1 个 P1 级证据强度缺陷（等价性签名覆盖不足），以及 1 个 P1 级制度缺口（V09 六类无机器门禁、属自证）。建议下一阶段不进 P1 功能开发，先做「证据硬化 + 制造条件收敛」，并把可证伪门禁补上。**

复核时间 2026-12-22 20:57 GMT+8；用户背景：Codex 已无法复核。复核对象为 `runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/`（V07/V09）与 `20261222-2020-ab-terminal/`（A/B 终检）。复核定位为**只读自检**，不改任何历史证据、不改候选 26、不改工具源码。

## 一、复核方法（刻意与生成侧解耦）

- 新增 `self_review_probe.py`：不 import `build_v07_v09.py`，自己解析 epcb2 行（`<header>||<attrs>|`），独立重算 SHA、记录直方图、签名、`pulse_geometry.measure/copper_review` 复算值。
- 新增 `diff_forensics.py`：按 `id` 配对逐字段比对两份 PCB，定位 8 行差异的具体归属。
- 另跑 `pulse_preflight.py --r2 --require-ready` 取真实退出码（管道 `tail` 会吞掉退出码，已改为重定向到文件再读 `$?`）。

## 二、可复现结果：26/27 通过

| 复核项 | 结果 |
|---|---|
| 25 项 `artifacts` 路径 + SHA-256 实测 | OK |
| `cli-evidence.json` 12 份捕获 SHA + 字节数实测 | OK |
| 候选 26 源 `0343af42…` / 当前 EDA 等价态 `241079ca…` SHA，且两者不字节相同 | OK |
| 发布的 7 类弱几何签名（用发布侧算法）两侧可复现且彼此一致 | OK |
| 记录类型直方图一致（2563 条，35 类） | OK |
| `measure`/`copper_review` 对绑定 PCB 复算 == 发布的 geometry/copper | OK |
| 等价性声明「复算报告除摘要外相同」可复现 | OK |
| 235.208 mm / 55.56 mV / 81.36 mV / 18.64 mV / BLUE 14.142 mm / 0.7797 mm / 0.5588 mm / 55 泪滴 / 48 过孔 / 7 loops / 117 paths | 全部由当前 PCB 重算复现 |
| 25 checks / 40 components / 67 power_pins，所有 evidence 键可解析为 artifact | OK |
| `artifacts.pcb` == `--pcb`；`stage=final` | OK |
| `verdict.json` scope 限定覆盖/哈希新鲜度、boundaries 承认字节不同与独立复核缺位 | OK（无过度宣称） |
| **全字段签名一致性（增强检查）** | **FAIL：`POURED` 一处** |

**常数出处已追，非编造**：回流铜 23.6 mV / 12 孔 2.2 mV 来自 `examples/F_Pulse_R2/REVIEW.md:8`；167 mW / 184 °C/W / 31 °C / 81 °C 来自 `DESIGN.md:28` 与 `REVIEW.md:11`；BLUE 基线 14.320985 mm 来自 `20261222-0915-r2/result.json:19`。

## 三、分级发现

### 🔴 P1-1 等价性证据强度不足（结论对，论证不够）

`evidence/equivalence.json` 的 7 类签名中，`POUR`/`POURED` 只取 `netName`/`layerId`，`COMPONENT` 只取 `x/y/angle/layerId`，`TEARDROP` 不含 `path`。这些签名**无法单独证明**"same routing/placement/teardrop/pour geometry"。

增强检查用全字段签名发现 `POURED` 不一致；`diff_forensics.py` 定位 8 行差异的真实归属：

- 5 行 `TEARDROP`：仅 `ticket` 从 9017–9021 重编号为 2559–2563，几何 `path`/`netName`/`layerId` 不变；
- 1 行 `DOCHEAD`：`client`、`updateTime`、`version` 元数据变化；
- 2 行 `POURED`：`pourFill` 各填充段 `id` 重新生成（32 位 id 文本替换），**数值序列完全一致**（2748 / 605 个数，max abs diff = 0.0），JSON 长度也一致（52658 / 10841）。

即：几何数值确实相同，`equivalence.json` 的结论成立；但差异不是笼统的 "save/repour metadata"，而是**POURED 填充块 id 重生成 + ticket 重编号 + DOCHEAD 元数据**，且现有弱签名看不见 POURED 的 `pourFill`。另外 `measure`/`copper_review` 复算报告不覆盖 pourFill 轮廓，补强作用有限。

**风险**：若日后铺铜轮廓真的被改写而网名/层不变，现有签名仍会判"等价"，CLI live 证据将被错误地挪用到候选 26 上。这正是 `counts_collision` 契约想堵的那类洞。

**可执行修复**（列为下一阶段 P0-1，不在本次复核中改历史证据）：新增 `evidence/equivalence-v2.json` 与独立探针，签名改为数值规范化全字段（对 `path`/`pourFill` 数值序列做签名、排除 `ticket`/`client`/`updateTime`/`id` 等易变字段），并附差异归因表；`equivalence.json` 的 conclusion 措辞以追加说明方式更正，不重写历史。

### 🟡 P1-2 V09 六类无机器门禁，属自证

`engineering/tools/check_pcb_stage.py` 脚本自述「does not run EDA or measure geometry」，只校验覆盖与哈希新鲜度；末尾也打印 "Review accuracy ... still require their own checks"。**V09 六类的字段完整性、数值与 geometry/copper/gerber 的一致性、`open_items` 与 `not_applicable` 的合理性，没有任何机器门禁**。本次复核等于人工临时补了一次门禁，但不可持续、不可由第三方一键重放。

**可执行修复**（下一阶段 P0-2）：新增 `contest/BoardCraft/tools/check_v09_review.py`，校验 6 类必需字段、`evidence` 键可解析、关键数值可由 geometry/copper/gerber 复算、`pass` 类不得带未关闭的硬阻断、`not_applicable` 必须带分类依据；配 5–8 个反例探针。把"自证"变成"可证伪"。

### 🔵 P2 观察项（非缺陷）

- `THERMAL` 明确写"沿用同工况估算"、非实测非仿真；`PI` 的 `open_items` 明确写"压降为设计估算而非实测或仿真"；六类合计 14 项 `open_items` 如实列出；`not_applicable` 仅 4 项有分类依据。措辞诚实，未把待做验证写成通过。
- `FAB` 的"58 处 Arial 丝印沿用 R2 复核"属沿用而非当前重算，考虑到候选 26 只改 BLUE 网与铜路，合理；但若要严格，可加 STRING/POLY 记录签名佐证。
- 提交状态：**未提交、未推送**，4 个已改文档 + 1 个未跟踪证据目录 + 本复核目录，按约定等用户确认。

## 四、当前真实阻塞态（不是文档口径，是刚跑出来的）

- `pulse_preflight.py --r2 --require-ready` 真实退出码 **2**，`production_release=false`；四组未关闭：USB1 USB-C 插合深度、LED1 RGB 亮度与钢网、SW1/SW2 按键装配、C1/C3 稳压器有效电容。
- `production HOLD`、不排名、分差 null 不变；`ranking_blockers` 非空；BLUE 近端回流场求解、样机实测/EMC 认证/热实测/DFM、板厂与装配厂能力版本及共同制造条件、材料归属授权确认与 `SOURCES.md` 澄清均待处理。
- CLI 侧 `doctor connected:true` 仍在（用户窗口），本复核未调用任何 EDA 写操作。

## 五、下一阶段开发建议

**阶段命名建议：`P0.4 证据硬化与制造条件收敛`。理由：Codex/第三方复核缺位后，唯一能替代"第二方信任"的是可证伪的机器门禁与明确的制造输入；在门禁补齐、制造条件确认前直接进 P1 布线/排名开发，等于把未验证结论固化进下一版，返工成本更高。**

| 顺序 | 动作 | 完成判据（可判定） |
|---|---|---|
| P0-1 | 升级等价性证据：数值规范化全字段签名 + 差异归因表，追加 `equivalence-v2.json` 与探针，不重写历史 | 全字段/数值签名两侧一致；差异归因表逐行解释 8 行；反例中"改一个 pourFill 数值"必须被拒 |
| P0-2 | 新增 `check_v09_review.py` + 反例探针，纳入 `quality.py --check`/回归入口 | 六类字段/证据键/数值一致性一键复算通过；≥5 个反例按预期拒绝；231 项单测不回归 |
| P0-3 | 把两处门禁写进 `AGENTS.md`/`engineering/standards` 的规则路由与 `check_pcb_rule_gate.py`，让后续任务自动带上 | 规则门禁把新检查列为必需项；缺项时报错而非静默通过 |
| P0-4 | 提交并推送当前 4 个文档改动 + 证据目录（**需用户当次确认**） | `origin/main` 与本地一致，工作区 clean，HANDOFF/CURRENT-STATE 口径同步 |
| P1-1 | 制造条件收敛：preflight 四组逐项给出依据/实测计划，确认板厂与装配厂能力版本、共同制造条件 | `--require-ready` 退出码 0，`production_release=true`，四组有当前版本证据 |
| P1-2 | BLUE 近端回流场求解 + 样机实测计划（温升/NTC/EMC/ESD/USB 配合/DFM） | 场求解与实测计划落盘，明确哪些结论会因此改变 |
| P1-3 | 才谈 `ranking_blockers` 清零、分差计算与 P1 功能开发 | 独立复核缺位须以"门禁 + 证据可重放"记录在案，不得冒称已复核 |

**门禁铁律**：P0-1～P0-3 未完成前，不计算分差、不排名、不放行生产；每阶段产出落盘后再进下一阶段。若用户要求跳过硬化直接进 P1，须在 HANDOFF 明确记"自证风险未关闭"。

**独立复核替代方案（供决策）**：Codex 已无法复核，可选 ① 由用户在另一会话/另一台机用同一命令集重放 `self_review_probe.py` + 门禁并留证（组织意义仍偏弱）；② 引入第三方评审人/工具对证据包做只读重放并签署结论；③ 明确接受"以机器门禁 + 可重放证据替代组织独立复核"，并把这个决定写进 HANDOFF 与 `SOURCES.md`。**我不替用户做这个决定，也不把本次自检说成独立复核。**

## 六、边界

本复核是 WorkBuddy 单方只读自检，**不等于 Codex/第三方组织意义上的独立复核**；未运行 EDA 写操作、未证明样机性能/仿真/合规、未改变生产 HOLD、不排名、分差 null 的边界。候选 26、原版、工具源码、全局 Skill、安全策略均未改。

复现：`cd runs/P0-Pulse-R2-BLUE/20261222-2057-self-review && PYTHONPATH=E:/Temp/BoardCraftGeometry python -B self_review_probe.py`；差异归属见 `diff_forensics.py`。
