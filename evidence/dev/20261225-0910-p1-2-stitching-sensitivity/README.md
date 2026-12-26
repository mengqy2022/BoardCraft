# 假设性 GND 缝合过孔位置的纯几何敏感性评估（离线）

**判定**：`HYPOTHETICAL_GEOMETRY_SENSITIVITY_ONLY_NOT_EVIDENCE`
**标记**：`NOT_EVIDENCE` · `NOT_FIELD_SOLVE` · `NOT_RETURN_CURRENT_PROOF` · `NOT_DRC_OR_DFM_APPROVAL` · `DOES_NOT_MODIFY_PCB_OR_CLOSE_A3_OR_STAGE_B`
**探针**：`30/30 PASS`（15 正例 + 15 负例/边界）

## 先说物理边界（避免误读）

- 新增 GND 缝合过孔**不改变已铺铜多边形**，所以对面层 GND 覆盖比例 `0.522903` **保持不变**；本评估**不声称覆盖率提升**。
- 可判定的只有：若新增假设性 GND 缝合过孔，换层点/沿线采样点到最近 GND 过孔的**最短几何距离**如何变化。它**不是**回流路径长度、回路电感、阻抗或场量。
- 候选点不写回 PCB、不重铺铜、不跑 EDA、不验证 DRC/DFM/电气连接；不改冻结真源、不放宽生产门禁。

## 一条命令复放

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
"$PY" -B "D:/workplace/workplace_Embedded/runs/P0-Pulse-R2-BLUE/20261225-0910-p1-2-stitching-sensitivity/stitching_sensitivity.py"
"$PY" -B "D:/workplace/workplace_Embedded/runs/P0-Pulse-R2-BLUE/20261225-0910-p1-2-stitching-sensitivity/stitching_sensitivity.py" --self-test
```

7 份只读 SHA 绑定：A2 冻结 PCB、`stage_a_geometry.json`、`topology_reachability.json`、`gap_intervals.json`、`pulse_geometry.py`、`contest_pins.py`、`stage_a_geometry.py`。铺铜解析与 A2 `reference_plane_gaps` 同源（按层 union 后面积 `1771.498 / 2208.52 mm²` 与 A2 逐项一致，现有 3 个 GND 过孔均严格位于两层 GND 铺铜内）。

## 候选生成与可行性口径

- 沿 BLUE 5 段折线累计弧长每 `10 mil` 采样，沿法向 ±`30/50/70/100 mil` 偏移，落在 A2 近端窗口 `[1000,1037,1770,1714] mil` 内。
- **几何不相交约束**（非 DRC 规则）：距 BLUE 中心线 ≥ `17 mil`（24 mil 盘半径 12 + 10 mil 线半径 5）、距任一现有近端过孔中心 ≥ `24 mil`（两 24 mil 盘不重叠）。共得 **485** 个几何不相交候选。
- **缝合可行性约束**：候选中心须 `Point.within` 两层 GND 铺铜多边形，共 **192 / 485** 个。未计焊盘重叠、热焊盘、阻焊与电气连接；仅以中心点严格在铜内为口径，与现有 3 个 GND 过孔同口径。
- 主 `objectives` 只从 192 个可行候选中贪心；`objectives_unfiltered_reference` 保留 485 点无约束理论下界作对照，**不得作为布局建议**。两组结果不同，证明可行性约束确实起作用。

## 基线（现有 3 个 GND 缝合过孔，59 个沿线采样点）

| 指标 | 基线 |
| --- | --- |
| V1 `(1254,1414)` 最近 GND 过孔 | `147.8513 mil` |
| V2 `(1520,1514)` 最近 GND 过孔 | `415.0301 mil` |
| `minimax_layer_change`（两换层点距离最大值） | `415.0301 mil` |
| `route_max_nearest`（沿线最疏点到最近 GND 过孔） | `443.0011 mil` |
| `route_mean_nearest`（沿线均值） | `227.9716 mil` |
| 对面层 GND 覆盖比例 | `0.522903`（**不变**） |

基线与 A2 拓扑分析逐项一致（V1 `147.8513`、V2 `415.0301`、3 个 GND 过孔到 BLUE 距离 `74.0 / 111.8258 / 130.8014 mil`）。

## 贪心结果（仅 192 个两面 GND 铜内可行候选）

### 目标 A：`MINIMAX_LAYER_CHANGE`（压低两换层点的最差距离）

| 新增数 | 假设性坐标 (mil) | 锚点段/法向偏移 | V1 / V2 距离 (mil) | minimax (mil) | 沿线 max / mean (mil) |
| --- | --- | --- | --- | --- | --- |
| +1 | `(1445.4535, 1481.8799)` | `abf926da` t=65.9966 / +30 | `147.8513 / 81.1719` | **147.8513** (-267.1788) | `173.8316 / 94.4963` |
| +2 | `(1293.0588, 1444.0)` | `29ebc9cc` t=39.0588 / +30 | `49.2503 / 81.1719` | **81.1719** (-66.6794) | `128.6217 / 70.3594` |
| +3 | `(1520.0, 1484.0)` | `ceec212c` t=0 / -30 | `49.2503 / 30.0` | **49.2503** (-31.9216) | `116.5269 / 61.3172` |

### 目标 B：`MINIMAX_ROUTE_COVERAGE`（压低沿线最疏点距离）

| 新增数 | 假设性坐标 (mil) | 锚点段/法向偏移 | V1 / V2 距离 (mil) | 沿线 max (mil) | 沿线 mean (mil) |
| --- | --- | --- | --- | --- | --- |
| +1 | `(1447.8799, 1399.4535)` | `abf926da` t=9.4281 / -30 | `147.8513 / 135.3596` | **167.4342** (-275.5669) | `99.6776` |
| +2 | `(1520.0, 1484.0)` | `ceec212c` t=0 / -30 | `147.8513 / 30.0` | **165.2274** (-2.2068) | `80.4142` |
| +3 | `(1290.9607, 1309.5393)` | `0fc33c36` t=28.6378 / -100 | `110.8067 / 30.0` | **112.2761** (-52.9513) | `72.7113` |

**共同关键点**：`(1520.0, 1484.0)` 出现在两种目标的 +3 / +2 步（V2 近旁 30 mil、两面 GND 铜内），是几何邻近度上的共同敏感位置。目标 A 三颗后 minimax 由 `415.0301` 降至 `49.2503 mil`（-88.13%）；目标 B 三颗后沿线 max 由 `443.0011` 降至 `112.2761 mil`（-74.65%）。这些数字**只是几何邻近度敏感性**，不是回流性能提升。

## 解释边界与红线

1. 17/24 mil 是铜盘几何不相交条件，不是板厂 DRC 间距或可制造性判据；192 个候选是否可实际放置须后续 EDA 与板厂确认。
2. 两面 GND 铜覆盖仅按中心点 `within` 判定，未计焊盘重叠、热焊盘、阻焊与真实电气连接。
3. 未重铺铜，故 `0.522903` 覆盖比例不变；**不声称覆盖率提升**，不构造绕行路径长度或代价代理量。
4. 不调用 `validate_solve_result`、不写 `solve_result.json`、不产生场量、不关闭 A3 或阶段 B。
5. 状态不变：U2 `blocked`、waive ≠ closed、生产 HOLD、不排名、分差 null、`ABC_NOT_ADMITTED` 10 项阻断、`--require-ready` 退出 2、未提交未推送。

## 交付文件

| 文件 | 内容 |
| --- | --- |
| `stitching_sensitivity.py` | 7 份只读 SHA 绑定 + 同源铺铜解析 + 485/192 候选池 + 双目标贪心 + 无约束下界对照 + 30 探针 |
| `stitching_sensitivity.json` | 基线、候选池、两组可行贪心、两组无约束对照、解释边界 |
| `sensitivity_probes.json` | 30/30 PASS |
| `verdict.json` | 结论与绑定状态 |
