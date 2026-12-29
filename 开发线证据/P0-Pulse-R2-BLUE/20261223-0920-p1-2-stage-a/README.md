# P1-2 阶段 A · 可合法执行部分（A2 几何细化 + A3 来源登记）

**状态**：`PARTIAL_A2_A3_REGISTERED_ONLY`，**阶段 A 未关闭、P1-2 未关闭、P1-3 未进入**。
用户 2026-12-23 09:20 在「Codex 缺席下按哪条走」中选「先做阶段 A 离线准备（推荐）」；本目录是 `20261222-2350-p1-2-plan/PLAN.md` 阶段 A 中**不依赖责任方原件**的部分。

## 一条命令复放

在 `D:/workplace/workplace_Embedded` 下执行（必须用带 shapely 的解释器）：

```bash
"D:/software/FreeCAD 1.1/bin/python.exe" -B runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.py --self-test
```

- 退出 0 = 基线 OK + 探针 PASS；`stage_a_geometry.json` 为几何细化结果，`negative_probes.json` 为反例结论。
- 输入共 6 份（PCB、stage、copper、geometry、review、blue_return_baseline），逐份记 SHA-256；`pcb_sha256` 必须与 PCB 实测、stage.artifacts.pcb、copper/geometry、基线**五方一致**，否则 `errors` 非空、退出 1。
- 探针 **6/6**：改基线 SHA、改 copper SHA、改发布舍入长度、删一段 BLUE 走线、改近端半径、未变异基线；全部在隔离副本，真实 PCB 与证据只读。

## A2 结果（全部由当前候选 26 PCB 重算）

| 项 | 值 | 说明 |
|---|---|---|
| BLUE 走线 / 过孔 / 焊盘网 | 5 / 2 / 2 | 层 1 三段、层 2 两段；过孔 (1254,1414)、(1520,1514) |
| BLUE 总长 | **14.142438 mm** | 与 `selected_c26.json` 精确值一致；`copper.json` 的 14.142 为舍入锚点 |
| 近端窗口 | 半径 200 mil，`[1000,1037,1770,1714]` mil | 明示口径，半径改动会被探针检出 |
| 窗口内过孔 | 8 个（BLUE 2、GND 3、GREEN 2、3V3 1） | 最近 GND 过孔 74 mil |
| 同层异网最小边缘距 | **10.0 mil**（RED） | 116 组比较、94 组跨层排除；**不含焊盘/过孔**，与发布全局最小异网间距 9.217 mil 口径不同，不冲突 |
| 对面层 GND 参考铜缺口 | **6.747318 mm（265.64 mil）** | 5 段合计；覆盖率最低 0.192049（层 2 的 166 mil 段对层 1 参考铜） |

**必须随数值一起读的三条**：
1. 3 个邻近 GND 过孔 `proven_return_for_blue=false`。基线已证明 7 个 loops 全是电源脚去耦回路、`loops_mentioning_blue` 为空，本轮**没有**把它们说成 BLUE 专用回流过孔。
2. 参考铜覆盖比例只描述 `POUR/POURED` 轮廓与 BLUE 中心线的几何相交长度，**不是**回流路径、平面完整性或场求解结论。
3. 近端间距只取同层异网 LINE，不含焊盘与过孔；不要拿 10.0 mil 去替换发布口径 9.217 mil。

## A1 / A3 如实登记，不伪造

- **A1 层叠与材料**：`BLOCKED_EXTERNAL_INPUT`。需板厂能力版本（层叠、Dk/Df、铜厚、阻焊与公差）+ 责任方原件与 `attestation`（与 preflight 输入 ② 共用能力版本）。设计侧复算或资料页不得冒充。
- **A3 激励/边界**：`SOURCES_REGISTERED_NO_VALUES_FILLED`，`filled_values=0`。4 项（激励波形与频率/上升沿、端口定义、边界条件与求解域、求解器与网格收敛）全部 `missing_sourced_value` / `not_executed`。唯一相关线索是 `PCB_STAGE_FINAL.json` 的整板 SI 条件「SWD ≤1 MHz / I²C 100 kHz，实测与仿真未做」，**不可用作 BLUE 专用激励定义**。

## 边界与下一步

- 纯离线几何重算与来源登记，不跑 EDA、不做场求解、不测样机、不证明仿真/合规；几何改动需重跑本脚本生成新基线，**不得改写候选 26 正式字节**。
- 未改 V09 六类结论、契约、`preflight.json`、`effective_uf`、`production_release`/`hardware_tested`、全局 Skill、安全策略；生产 HOLD、不排名、分差 null、`--require-ready` 退出 2 不变。
- 下一步按 `PLAN.md`：A1 原件入槽位 → A3 设计侧给出并标注来源 → 阶段 B 选求解器跑两档网格收敛并留原始数据 → 阶段 C 实测/DFM（需责任方）。**阶段 B/C 未执行前不进入 P1-3**。
- 独立复核替代方案仍留用户决策、不代决；本目录不构成组织意义独立复核。
