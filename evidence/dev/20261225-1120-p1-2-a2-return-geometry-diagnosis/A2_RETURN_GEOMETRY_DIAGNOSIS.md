# A2 BLUE 回流几何诊断汇总

**判定**：`A2_RETURN_GEOMETRY_DIAGNOSIS_SUMMARY_NOT_EVIDENCE`
**标记**：`A2_RETURN_GEOMETRY_DIAGNOSIS_SUMMARY_NOT_EVIDENCE` · `GEOMETRY_TOPOLOGY_ANALYSIS_ONLY_NOT_EVIDENCE` · `NOT_EVIDENCE` · `NOT_FIELD_SOLVE` · `NOT_RETURN_CURRENT_PROOF` · `NOT_DRC_OR_DFM_APPROVAL` · `DOES_NOT_MODIFY_PCB_OR_CLOSE_A3_OR_STAGE_B`

本汇总只读串联四份已落盘证据，定位 V1/V2 与沿线的几何薄弱环节；**不重算场量、不重铺铜、不证明回流路径、不声称覆盖率提升**。

## 1. 证据链与一致性

| 步骤 | 证据 | verdict | SHA-256 (前 12) | errors |
| --- | --- | --- | --- | --- |
| 1 | `topology` | `TOPOLOGY_REACHABLE_DIRECT_PROJECTION_DEGRADED_NOT_RETURN_PROOF` | `09caea3ecd24` | 0 |
| 2 | `gap_intervals` | `GAP_INTERVALS_RESOLVED_NOT_RETURN_PROOF` | `88ef8df31bd4` | 0 |
| 3 | `stitching_sensitivity` | `HYPOTHETICAL_GEOMETRY_SENSITIVITY_ONLY_NOT_EVIDENCE` | `5133db2d2848` | 0 |
| 4 | `candidate_ranking` | `HYPOTHETICAL_GEOMETRY_DISTANCE_RANKING_ONLY_NOT_EVIDENCE` | `f81c5777dbf6` | 0 |

交叉一致性 **14/14 PASS**：upstream_errors_empty；topology_binding_chain_ok；upstream_bindings_match_frozen；v1_v2_distances_consistent；covered_ratio_consistent；total_gap_consistent；gnd_pour_area_consistent；candidate_pool_consistent；top3_matches_ranking；shared_key_point_present；blue_route_length_consistent；no_dedicated_blue_return_via；no_forbidden_phrases；no_solve_result_written

## 2. 诊断基线（A2 冻结 PCB）

- BLUE 单一简单路径、5 段、总长 `556.788888 mil` = `14.142438 mm`；换层点 V1 `(1254,1414)` (L1→L2, 35.8067%)、V2 `(1520,1514)` (L2→L1, 91.0199%)。
- 参考面：3 颗现有 GND 缝合过孔使双面 GND 铜在用户结构口径下拓扑连通（**模型假设**），BLUE 专用回流过孔 **0**。
- V1 最近 GND `147.8513 mil`、V2 `415.0301 mil`、minimax `415.0301 mil`；沿线 max `443.0011` / mean `227.9716 mil`（59 采样点）。
- 对面层 GND 直接投影加权覆盖率 `0.522903`、总缺口 `265.6424 mil` = `6.747317 mm`；铺铜面积 `1771.498 / 2208.52 mm²`（L1/L2）。

## 3. 几何薄弱环节清单（按严重度）

| ID | 严重度 | 位置 | 关键指标 | 证据 |
| --- | --- | --- | --- | --- |
| **W1** | `CRITICAL_GEOMETRY_BOTTLENECK` | V2 换层点是最差 minimax 瓶颈，且相邻段端点中心线全为 GAP；via_id=34a9432b9ba7d60f, layer_change=L2 -> L1, adjacent_segment=ceec212c4a4e5b79 | nearest_gnd_via_mil=415.0301, minimax_layer_change_mil=415.0301, adjacent_segment_covered_ratio=0.478046, adjacent_segment_nearest_gnd_via_mil=415.0301 | `topology.layer_change_via_to_stitching_via[1]`, `gap_intervals.layer_change_via_coverage[1]`, `stitching_sensitivity.baseline.metric` |
| **W2** | `LONGEST_SEGMENT_GAP` | BLUE 段 29ebc9cc 直接投影覆盖率最低（唯一 DIRECT_WEAK），含最长同参考层连续缺口链；segment_id=29ebc9cc7e14bc45, signal_layer=2, reference_node=GND_L1, longest_chain_arc_interval_mil=[232.356, 340.379], longest_chain_reference_layer=1 | segment_gap_mil=134.1199, segment_gap_mm=3.406647, segment_covered_ratio=0.192049, direct_projection_class=DIRECT_WEAK, longest_continuous_chain_mil=108.023, longest_continuous_chain_mm=2.743784, nearest_gnd_via_mil=147.8513 | `topology.direct_projection_coverage.segments[2]`, `gap_intervals.continuous_gap_chains` |
| **W3** | `LAYER_CHANGE_WITHOUT_DEDICATED_RETURN` | V1 换层点相邻段端点中心线亦全为 GAP，两换层点均无 BLUE 专用回流过孔；via_id=ffc409e3fd595bc0, layer_change=L1 -> L2, arc_position_ratio=0.358067 | nearest_gnd_via_mil=147.8513, dedicated_blue_return_via_count=0, adjacent_segment_endpoints_all_gap=['ffc409e3fd595bc0', '34a9432b9ba7d60f'] | `topology.layer_change_via_to_stitching_via[0]`, `topology.reference_plane_graph`, `gap_intervals.layer_change_via_coverage` |
| **W4** | `EXISTING_STITCHING_MISALIGNED` | 现有最近 GND 过孔投影落在 BLUE 缺口内，沿线最疏点 443.0011 mil；gnd_via_id=35636d884e0dbed9, projection_arc_mil=103.0 | gnd_projection_state=GAP, gnd_distance_to_blue_mil=74.0, route_max_nearest_mil=443.0011, route_mean_nearest_mil=227.9716, route_sample_count=59 | `gap_intervals.gnd_stitching_via_projections`, `stitching_sensitivity.baseline.metric` |
| **W5** | `REFERENCE_CONTINUITY_DEGRADED` | 对面层 GND 直接投影连续性整体降级，无 DIRECT_CONTINUOUS 段；segment_count=5, continuous_gap_chain_count=6 | weighted_covered_ratio=0.522903, total_gap_mil=265.6424, total_gap_mm=6.747317, class_counts={'DIRECT_CONTINUOUS': 0, 'DIRECT_PARTIAL': 4, 'DIRECT_WEAK': 1} | `topology.direct_projection_coverage`, `gap_intervals.summary` |

### 逐段画像

| BLUE 段 | 信号层 | 对面参考 | 长度 (mil) | 覆盖率 | 缺口 (mil / mm) | 分类 | 最近 GND 过孔 (mil) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `fa009a0263e8f389` | L1 | GND_L2 | 123.0000 | 0.625203 | 46.1000 / 1.170940 | `DIRECT_PARTIAL` | 74.0000 |
| `0fc33c368b33ad2f` | L1 | GND_L2 | 76.3675 | 0.564905 | 33.2271 / 0.843969 | `DIRECT_PARTIAL` | 76.6551 |
| `29ebc9cc7e14bc45` | L2 | GND_L1 | 166.0000 | 0.192049 | 134.1199 / 3.406647 | `DIRECT_WEAK` | 147.8513 |
| `abf926da0ab7e795` | L2 | GND_L1 | 141.4214 | 0.815462 | 26.0977 / 0.662881 | `DIRECT_PARTIAL` | 279.7320 |
| `ceec212c4a4e5b79` | L1 | GND_L2 | 50.0000 | 0.478046 | 26.0977 / 0.662881 | `DIRECT_PARTIAL` | 415.0301 |

口径提醒：`29ebc9cc` 段内缺口 `134.1199 mil` 与同参考层最长连续缺口链 `108.023 mil`（弧长 `[232.356, 340.379]`）为不同统计口径（后者不跨换层合并），并非数值冲突。

## 4. 假设性改进敏感性（不是布局建议、非回流证明）

- 几何不相交候选 **485** → 两面 GND 铜内可行 **192**。
- 目标 A `MINIMAX_LAYER_CHANGE` +3 颗：`415.0301 → 49.2503 mil`（相对基线 Δ `-365.7798 mil`）；选点 `(1445.4535, 1481.8799)` / `(1293.0588, 1444.0)` / `(1520.0, 1484.0)`。
- 目标 B `MINIMAX_ROUTE_COVERAGE` +3 颗：`443.0011 → 112.2761 mil`（相对基线 Δ `-330.725 mil`）；选点 `(1447.8799, 1399.4535)` / `(1520.0, 1484.0)` / `(1290.9607, 1309.5393)`。
- 两目标共同关键点 `[1520.0, 1484.0]`（距 V2 `30.0 mil`，两面 GND 铜内）。
- 192 点按 `min(d_V1,d_V2)` 排序最近 3 个：**HYP_395** `(1498.7868, 1535.2132)` 30.0000 mil / **HYP_411** `(1520.0000, 1484.0000)` 30.0000 mil / **HYP_412** `(1520.0000, 1544.0000)` 30.0000 mil；最小距离 30.0000 mil 上共 5 点并列（含 V1 侧 `HYP_128`、`HYP_102`）。
- 新增缝合过孔不重铺铜，对面层 GND 覆盖比例 `0.522903` **不变**。

## 5. 解释边界与红线

1. 本汇总只串联既有几何/拓扑证据，不重跑 EDA、不重铺铜、不产生场量、不调 validate_solve_result、不写 solve_result.json。
2. 换层点与沿线最近 GND 过孔距离是几何邻近度，不是回流路径长度、回路电感、阻抗或电流密度。
3. 参考面 1 个连通分量只表示双面 GND 铺铜经 3 颗缝合过孔在拓扑上相连（用户结构口径的模型假设），不证明高频回流或低阻抗。
4. 新增缝合过孔不改变已铺铜多边形，对面层 GND 覆盖比例 0.522903 不变；不声称覆盖率提升。
5. 17/24 mil 为铜盘几何不相交条件，两面 GND 覆盖仅按中心点 within 判定；未计焊盘重叠、热焊盘、阻焊、DRC/DFM 与真实电气连接。
6. 所有假设性候选点均不写回 PCB、不作为布局建议；阶段 A/B/C、生产 HOLD、U2 blocked 与不排名状态均不变。

状态不变：U2 `blocked`、waive ≠ closed、生产 HOLD、不排名、分差 null、`ABC_NOT_ADMITTED` 10 项阻断、`--require-ready` 退出 2、未提交未推送。
