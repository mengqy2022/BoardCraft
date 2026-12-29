# P0-3 · 两处门禁注册进规则路由/规则门禁 + v2 登记进 artifacts（2026-12-22 22:06）

**结论：P0-3 完成，`check_pcb_rule_gate.py` 现在对 V09 门禁与 `equivalence-v2.json` 的缺项/过期/未登记报错而非静默通过；v2 已登记进 `PCB_STAGE_FINAL.json` 的 artifacts。9/9 反例探针按预期拒绝，全套 234 项回归与五组门禁通过。**

正在使用 boardcraft-contest v1.0.0（底座 boardcraft v3.0.2）；本次适用：规则维护（PCB 规则路由/规则门禁）与 P0.4 证据硬化 P0-3。完成的是配置注册、登记与反例复放；未跑 EDA 写操作，不证明样机性能/仿真/合规。

## 改了什么（5 处，最小必要改动）

| 文件:位置 | 改动 |
|---|---|
| `contest/BoardCraft/../runs/.../20261222-2046-v07-v09/PCB_STAGE_FINAL.json` | artifacts **追加一个键** `equivalence_v2`：`{path: "evidence/equivalence-v2.json", sha256: b7fa9e81…}`；25 → 26 个 artifacts |
| `engineering/tools/check_pcb_rule_gate.py:1-3,48-75` | 追加 `hashlib/json/re` 导入与 P0-3 检查段：工具/测试/证据/阶段记录 4 个文件存在；`AGENTS.md`、`HARDWARE_RULE_ROUTING.md`、`PCB_STAGE_REVIEW.md` 三处必须含 `check_v09_review.py` 与 `equivalence-v2.json` 入口；阶段记录 artifacts 必须登记 `equivalence_v2` 且 path/SHA-256 实测一致 |
| `AGENTS.md:3` | 规则路由段追加一条：V09 六类须跑 `check_v09_review.py`，等价性按 `equivalence-v2.json` 规范化签名复核并登记进 artifacts，缺项/过期/未登记按 BLOCKED |
| `engineering/standards/HARDWARE_RULE_ROUTING.md` | 「分别记录」段追加两处门禁入口与「由 `check_pcb_rule_gate.py` 强制检查、缺项报错」口径 |
| `engineering/standards/PCB_STAGE_REVIEW.md` V09 章节 | 追加 `check_v09_review.py` 一键复放命令、回归测试入口、v2 登记要求与「不跑 EDA/不测几何/不证明性能合规」边界 |

复现命令：

```
python -B engineering/tools/check_pcb_rule_gate.py
python -B runs/P0-Pulse-R2-BLUE/20261222-2206-p0-3-registration/register_stage_artifact.py   # 幂等
python -B runs/P0-Pulse-R2-BLUE/20261222-2206-p0-3-registration/probe_negative.py
```

## ⚠️ 契约变更（必须显式知道的一件事）

登记 v2 会改写阶段记录字节：`9b7cc0eb…` → **`40d12bcb…`**。而 `equivalence-v2.json` 的 `inputs.stage_record.sha256` 记录的是 **21:42 生成时的快照** `9b7cc0eb…`，现在不再等于当前阶段记录。

处理口径（写在 `stage_record_change.json`，**不改写任何历史证据**）：
- 该字段语义是「生成 v2 时所依据的阶段记录版本」，属历史快照，P0-3 登记变更字节是设计预期；
- v2 的另外三份 inputs（候选 26 源 `0343af42…`、当前 EDA 等价态 `241079ca…`、原 `equivalence.json` `1e3d88e4…`）仍字节一致且为当前值；
- 已 grep 确认：除生成脚本写入、本轮登记脚本读取外，**没有常驻门禁把该快照当当前值校验**；
- v2 `boundaries` 里「not registered … registration is part of P0-3」这条边界由本轮关闭，v2 文件本身一字未改（SHA 仍 `b7fa9e81…`）。

老雷的话：**契约冻结，变更走正式流程并同步所有证据**。这次是追加登记而非改字段，四处文档 + 阶段记录 + 规则门禁 + 交接记录同步完成，没有静默漂移。

## 反例探针（9/9 拒绝，1 正对照）

`probe_negative.py` 在 `E:/Temp` 建隔离的工作区骨架（复制真实门禁脚本与它检查的 17 个文件），每个 case 只删/改一个入口，再以子进程跑真实门禁、校验退出码非 0 且命中预期报错标签：

| 反例 | 预期报错标签 |
|---|---|
| `missing_v09_gate_tool` | `P0-3 required V09 review gate tool missing` |
| `missing_v09_gate_test` | `P0-3 required V09 gate regression test missing` |
| `missing_equivalence_v2` | `P0-3 required equivalence-v2 evidence missing` |
| `v09_entry_removed_AGENTS` | `V09 gate entry missing from AGENTS.md` |
| `v09_entry_removed_routing` | `V09 gate entry missing from rule routing` |
| `v2_entry_removed_stage_standard` | `equivalence-v2 entry missing from stage-review standard` |
| `v2_not_registered` | `equivalence_v2 missing from stage artifacts` |
| `v2_registered_sha_stale` | `equivalence_v2 SHA-256 is stale` |
| `v2_registered_path_wrong` | `equivalence_v2 artifact path mismatch` |

正对照 `control_untouched_skeleton` 返回 0 且打印 `PCB rule gate OK`，证明探针不是把所有输入都判失败。**真实工作区文件全程只读**，所有变异只发生在临时目录。

## 回归与门禁复验（P0-1～P0-3 落地后）

| 项 | 结果 |
|---|---|
| `unittest discover -s tests -p "test_*.py"` | **234 tests OK**（84.309s） |
| `check_pcb_rule_gate.py`（新版） | OK，含新增检查项 |
| `check_pcb_stage.py --stage final`（26 个 artifacts） | OK |
| `check_v09_review.py`（真实证据包） | OK |
| `quality.py --check` / `electrical.py --check` | 通过，veto []，production HOLD |

## 已知边界（假设标价）

- 规则门禁新增检查引用工作区 `runs/` 与 `contest/BoardCraft/` 下的证据/工具文件。**干净 clone 需先取回这些证据包**，否则门禁会按「缺项」报错——这正是「缺项报错而非静默通过」的预期行为，不是回归。
- 门禁只做静态注册检查：工具存在、文档入口、artifacts 登记的 path/SHA。**不在规则门禁里跑 V09 门禁子进程**，避免把一个纯文档/入口门禁变成执行门禁；V09 门禁由 `unittest discover` 与本轮命令单独复放并留证。
- 本轮未改 `equivalence-v2.json`、`equivalence.json`、两份 PCB、候选 26、原版、`check_v09_review.py`、全局 Skill、安全策略；未调 EDA 写操作。
- **门禁铁律**：P0-1～P0-3 已落地，但仍不等于组织意义上的独立复核；`ranking_blockers`、preflight 四组、共同制造条件、材料归属授权与 `SOURCES.md` 澄清、BLUE 近端回流场求解、实测/EMC 认证/热实测/DFM 仍待处理。生产 HOLD、不排名、分差 null、`pulse_preflight --r2 --require-ready` 退出 2 不变。
- **未提交、未推送**，按约定等用户确认。下一步 **P0-4**（确认后提交推送）；之后才进 P1。
