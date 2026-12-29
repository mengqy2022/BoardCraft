# P1-2 · A3 激励来源化槽位 + B 场求解参数化骨架

**状态**：`A3 SOURCES_REGISTERED_NO_VALUES_FILLED` / `B NOT_EXECUTED`。**不是场求解、不是实测、不关闭 P1-2、不进入 P1-3。**

## 用户明示的 GND 结构口径（2026-12-23 15:18）

1. GND 不需要刻意使用过孔去连接；节点连线阶段可以不先考虑 GND 节点之间的连接。
2. 两层板顶层和底层铺铜都设为 GND，只需使用过孔连接两个铜片即可完成整个设备的 GND 布局。

本目录将其结构化为 `design_grounding_policy`（`source_type=DESIGN_TOPOLOGY_POLICY`），作为阶段 B 的**参考面建模假设**：L1/L2 双面 GND 铺铜，GND 过孔承担两面铜片缝合，而非逐信号配置专用回流过孔；不得以「BLUE 旁无专用回流过孔」直接判定回流失效。

口径边界（已写入骨架，不可越界）：该口径只描述**拓扑与直流连续性**，不证明高频回流阻抗、回路面积、参考铜缺口影响或 EMC 合规，也**不豁免** A1 板厂能力原件、A3 有依据激励数值、B 两档网格收敛、C 实测/DFM、16 项契约与 `--require-ready` 退出 0。

## 产出

| 文件 | 内容 |
|---|---|
| `a3_b_skeleton.py` | 只读构建器 + 未来阶段 B 结果校验器 `validate_solve_result` + 自测/负例探针 |
| `a3_b_skeleton.json` | A3 四项参数槽位（`value=null`、`filled_values=0`）、来源登记、GND 口径、B 求解器契约/输入绑定/两档网格计划/输出要求 |
| `skeleton_probes.json` | 21/21 探针（隔离临时目录正/负例，真实证据只读） |

## 一条命令复放

```bash
"D:/software/FreeCAD 1.1/bin/python.exe" -B runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/a3_b_skeleton.py --self-test
"D:/software/FreeCAD 1.1/bin/python.exe" -B runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/a3_b_skeleton.py
```

输入绑定：当前 PCB `2e186399c2d2df3456c3bb820daac289cdf39eb3c32e5c9359c0058f2a280ab3`，并逐份记 `stage_a_geometry.json` / `verdict.json` / `blue_return_baseline.json` / `PCB_STAGE_FINAL.json` 的 SHA-256；A2 锚点（5 段 / 2 过孔 / 14.142438 mm / 200 mil 窗口 / GND 3 个最近 74 mil / 对面参考铜缺口 6.747318 mm / 最低覆盖比 0.192049）只读抽取，不改写候选 26 正式字节。

## 未来阶段 B 结果怎么过门禁

求解器跑完后，结果 JSON 须满足 `validate_solve_result(result, ctx)`：

- `schema=p1-2-blue-return-solve-result-v1`，绑定 `pcb_sha256` 与 `a2_geometry_sha256`；
- `a1_material_sha256`、`a3_excitation_sha256` 均为 64 位 SHA，且对应输入在骨架绑定中已关闭（A1 不再是 `BLOCKED_EXTERNAL_INPUT`、A3 `filled_values >= 3`）；
- 求解器名称/版本/许可/输入格式与粗/细两档网格设置已固定；
- 至少两档不同网格，逐档提供原始数据与求解器日志路径（相对工作区根、禁止绝对路径越界）、输入 SHA、结果 SHA（与磁盘实算一致）；
- 关键量 `return_impedance_ohm` / `peak_current_density_A_per_m2` / `return_path_length_mm` 均为正有限数，且两档相对差（除以较大值）均 ≤ 求解前明示的正容差；
- `grounding_policy_acknowledged=true`；无真实场求解执行证据时不得置 `proven_return_for_blue=true`。

探针 21/21 含正例（输入关闭后接受）、未关闭输入拒绝、篡改 PCB/A2 SHA、A1/A3 未关闭、单档网格、缺原始数据/日志、结果 SHA 不符、绝对路径越界、超收敛容差、零容差、未确认 GND 口径、无依据回流声明等 13 类负例。合成文件只在系统临时目录用于校验器自测，**不落盘为真实证据**。

## 边界

不跑 EDA、不调用求解器、不输出任何场量数值、不测样机；A1 原件与 A3 有依据数值仍缺，阶段 B/C 未执行。不改写 V09 六类结论、16 项契约（仍 6/2/8）、`preflight.json`、`effective_uf`、生产 HOLD；不排名、不计算分差，不进入 P1-3。
