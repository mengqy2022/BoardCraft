# A2 参考铜缺口区间精确化与换层点覆盖判定（离线纯几何）

**判定**：`GAP_INTERVALS_RESOLVED_NOT_RETURN_PROOF`
**标记**：`GEOMETRY_INTERVAL_ANALYSIS_ONLY_NOT_EVIDENCE` · `NOT_EVIDENCE` · `NOT_FIELD_SOLVE` · `NOT_RETURN_CURRENT_PROOF` · `NOT_MEASUREMENT` · `DOES_NOT_CLOSE_A3_OR_STAGE_B`
**探针**：`23/23 PASS`（11 正例 + 12 负例/边界）

补齐 A2 拓扑分析明确留白的一项：`A2 未记录缺口落在每段的具体哪一端，故不推断换层点或过孔处是否位于缺口内`。本轮只做**同一解析口径下的一维区间分解**，回答"换层点与 GND 缝合过孔投影落点是否落在缺口内"，不推断场分布、不构造绕行路径代理量。

## 一条命令复放

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
"$PY" -B "D:/workplace/workplace_Embedded/runs/P0-Pulse-R2-BLUE/20261225-0845-p1-2-a2-gap-intervals/gap_intervals.py"
"$PY" -B "D:/workplace/workplace_Embedded/runs/P0-Pulse-R2-BLUE/20261225-0845-p1-2-a2-gap-intervals/gap_intervals.py" --self-test
```

- `--verify-only` 只读复核不写文件；6 份只读 SHA 绑定（A2 冻结 PCB、A2 几何 JSON、拓扑 JSON、`pulse_geometry.py`、`contest_pins.py`、`stage_a_geometry.py`），任一漂移即失败。
- 直接复用 `stage_a_geometry.blue_geometry` / `add_ground_pours` / `physical_pads`，与 A2 覆盖统计**同源同口径**，不重跑 EDA、不解析新格式、不做场求解。

## 逐段覆盖 / 缺口区间（t 从段起点起算，mil）

| BLUE 段 | 信号层→参考层 | 段长 | 覆盖区间 | 缺口区间 |
| --- | --- | --- | --- | --- |
| `fa009a02` | L1→GND_L2 | 123.0 | `[0, 76.9]` | `[76.9, 123.0]` |
| `0fc33c36` | L1→GND_L2 | 76.367532 | `[7.1294, 50.2699]` | `[0, 7.1294]`, `[50.2699, 76.3675]` |
| `29ebc9cc` | L2→GND_L1 | 166.0 | `[26.097, 32.9885]`, `[141.0115, 166.0]` | `[0, 26.097]`, `[32.9885, 141.0115]` |
| `abf926da` | L2→GND_L1 | 141.421356 | `[0, 115.3237]` | `[115.3237, 141.4214]` |
| `ceec212c` | L1→GND_L2 | 50.0 | `[26.0977, 50.0]` | `[0, 26.0977]` |

总覆盖 `291.1465 mil`、总缺口 `265.6424 mil = 6.747317 mm`、加权覆盖率 `0.522903`，与 A2 报值 `6.747318 mm` 仅差 1e-6 mm（逐段舍入），逐段 `covered_length_mil` / `covered_ratio` 全部一致。

## 回答 A2 留白的两个问题

### 1. 换层点中心线是否落在缺口内：两处换层点、4 个相邻段端点全部为 `GAP`

| 换层过孔 | 坐标 (mil) | 相邻段端点（信号层→参考层） | 中心线状态 |
| --- | --- | --- | --- |
| V1 `ffc409e3` | (1254,1414) | `0fc33c36` end (L1→GND_L2, t=76.3675) | `GAP` |
| V1 `ffc409e3` | (1254,1414) | `29ebc9cc` start (L2→GND_L1, t=0) | `GAP` |
| V2 `34a9432b` | (1520,1514) | `abf926da` end (L2→GND_L1, t=141.4214) | `GAP` |
| V2 `34a9432b` | (1520,1514) | `ceec212c` start (L1→GND_L2, t=0) | `GAP` |

这是**逐段按各自信号层→对面参考层口径分别判定**的中心线几何结果，不跨层合并为"换层点无参考"的单一结论，也不代表回流实际经过或不经过该点。

### 2. 3 个 GND 缝合过孔在 BLUE 折线上的投影落点状态

| GND 过孔 | 距 BLUE 中心线 (mil) | 投影落点 (mil) | 对面参考层 | 投影落点状态 |
| --- | --- | --- | --- | --- |
| `35636d88` | 74.0 | (1200,1340)，`fa009a02` t=103.0 | GND_L2 | **`GAP`**（该段缺口 `[76.9,123.0]`） |
| `f7726e11` | 111.8258 | (1200,1237)，开放端 t=0 | GND_L2 | `COVERED` |
| `ec93c9d8` | 130.8014 | (1200,1237)，开放端 t=0 | GND_L2 | `COVERED` |

距 BLUE 最近的缝合过孔 `35636d88` 其投影落点位于对面层缺口内；另两个过孔的投影都落在开放端覆盖区。这**不表示** `35636d88` 是或不是 BLUE 专用回流过孔，仅是可判定的几何线索。

### 同参考层连续缺口链（6 条，跨换层保持断开）

合计 6.747317 mm，最长一条 `108.023 mil = 2.743784 mm` 位于 `29ebc9cc` 中段（弧长 `[232.356, 340.379]`）；V1 两侧各一条 `26.0976 / 26.0970 mil` 缺口分属 GND_L2 / GND_L1，V2 两侧各一条 `26.0977 mil` 缺口分属 GND_L1 / GND_L2。跨换层处参考面已切换，因此**不合并**为单条链，也不构造绕行路径长度或代价代理量。

## 解释边界与红线

1. 一维区间分解只描述 A2 冻结 PCB 中对面层 GND 铺铜与 BLUE 中心线的几何相交，不证明高频回流路径或低阻抗。
2. 端点/投影落点判定采用 `TOL=1e-3 mil`（0.0254 µm）吸收 4 位小数舍入，避免把端点误判为 `UNDEFINED`；不改变几何结论。
3. 不调用 `validate_solve_result`、不写 `solve_result.json`、不产生场量、不关闭 A3 或阶段 B。
4. 冻结真源（A2 几何/PCB、拓扑 JSON、契约、preflight、阶段 A/B/C 证据、A3-4 锁、正式 `.sif` 模板、候选 26 PCB、CAM 归档）全部未改。
5. 状态不变：U2 `blocked`、waive ≠ closed、生产 HOLD、不排名、分差 null、`ABC_NOT_ADMITTED` 10 项阻断、`--require-ready` 退出 2、未提交未推送。

## 交付文件

| 文件 | 内容 |
| --- | --- |
| `gap_intervals.py` | 6 份只读 SHA 绑定 + 同源铺铜区间分解 + 换层点/投影落点/同参考层缺口链判定 + 23 探针 |
| `gap_intervals.json` | 逐段覆盖/缺口区间、换层点 4 端点状态、3 过孔投影落点、6 条缺口链、解释边界 |
| `gap_interval_probes.json` | 23/23 PASS（11 正例 + 12 负例/边界） |
| `verdict.json` | 结论与绑定状态 |
