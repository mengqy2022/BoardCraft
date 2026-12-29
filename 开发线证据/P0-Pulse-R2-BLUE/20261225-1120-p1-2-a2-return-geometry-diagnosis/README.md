# A2 BLUE 回流几何诊断汇总（只读串联四份已落盘证据）

**判定**：`A2_RETURN_GEOMETRY_DIAGNOSIS_SUMMARY_NOT_EVIDENCE`
**标记**：`GEOMETRY_TOPOLOGY_ANALYSIS_ONLY_NOT_EVIDENCE` · `NOT_EVIDENCE` · `NOT_FIELD_SOLVE` · `NOT_RETURN_CURRENT_PROOF` · `NOT_DRC_OR_DFM_APPROVAL` · `DOES_NOT_MODIFY_PCB_OR_CLOSE_A3_OR_STAGE_B`
**探针**：`29/29 PASS`（19 正例 + 10 负例）；交叉一致性 **14/14 PASS**

## 汇总范围

只读串联现有四份证据，不重算场量、不重铺铜、不写回 PCB：

1. `20261224-2310` 拓扑可达性 → 2. `20261225-0845` 缺口区间 → 3. `20261225-0910` 假设性缝合过孔敏感性 → 4. `20261225-1042` 192 候选距离排序。

9 份只读 SHA 绑定含 A2 冻结 PCB、A2 几何、四份上游 JSON 与三份几何工具源码；14 项交叉核对覆盖上游 errors 为空、上游内部绑定与冻结真源一致、V1/V2 距离、总缺口、覆盖比例、铺铜面积、候选池 485/192、top3、共同关键点、BLUE 总长、无专用回流过孔与禁止措辞。

## 几何薄弱环节清单（按严重度）

| ID | 严重度 | 定位与指标 |
| --- | --- | --- |
| W1 | `CRITICAL_GEOMETRY_BOTTLENECK` | V2 换层点 `(1520,1514)`，最近 GND `415.0301 mil`（minimax 瓶颈），相邻段端点中心线全 `GAP`，所在段 `ceec212c` 覆盖率 `0.478046` |
| W2 | `LONGEST_SEGMENT_GAP` | `29ebc9cc`（L2→GND_L1）段内缺口 `134.1199 mil / 3.406647 mm`、覆盖率 `0.192049`（唯一 `DIRECT_WEAK`）；同参考层最长连续缺口链 `108.023 mil / 2.743784 mm`（弧长 `[232.356, 340.379]`） |
| W3 | `LAYER_CHANGE_WITHOUT_DEDICATED_RETURN` | V1 `(1254,1414)` 最近 GND `147.8513 mil`，相邻段端点全 `GAP`；BLUE 专用回流过孔 `0`，双面 GND 拓扑连通仅模型假设 |
| W4 | `EXISTING_STITCHING_MISALIGNED` | 最近 GND 过孔 `35636d88` 投影落点 `(1200,1340)` 位于 `fa009a02` 缺口 `[76.9,123.0]` 内（`GAP`）；沿线最疏点 `443.0011 mil`、均值 `227.9716 mil` |
| W5 | `REFERENCE_CONTINUITY_DEGRADED` | 直接投影加权覆盖率 `0.522903`、总缺口 `265.6424 mil = 6.747317 mm`；`DIRECT_CONTINUOUS 0 / DIRECT_PARTIAL 4 / DIRECT_WEAK 1`、6 条连续缺口链 |

改进敏感性（非布局建议、非回流证明）：485→192 可行候选；目标 A +3 颗 minimax `415.0301 → 49.2503 mil`（相对基线 Δ `-365.7798`），目标 B +3 颗沿线 max `443.0011 → 112.2761 mil`（Δ `-330.725`）；共同关键点 `(1520.0,1484.0)`；192 点距离排序最近 3 `HYP_395 / HYP_411 / HYP_412`（V2 侧 30.0000 mil，5 点并列）。**覆盖比例 0.522903 不变**。

## 一条命令复放

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
"$PY" -B "D:/workplace/workplace_Embedded/runs/P0-Pulse-R2-BLUE/20261225-1120-p1-2-a2-return-geometry-diagnosis/diagnosis.py"
"$PY" -B "D:/workplace/workplace_Embedded/runs/P0-Pulse-R2-BLUE/20261225-1120-p1-2-a2-return-geometry-diagnosis/diagnosis.py" --self-test
```

## 交付文件

| 文件 | 内容 |
| --- | --- |
| `diagnosis.py` | 只读绑定 + 14 项交叉核对 + 薄弱环节清单 + 29 探针 |
| `a2_return_geometry_diagnosis.json` | 结构化汇总（证据链、基线、逐段画像、W1–W5、改进敏感性、一致性检查） |
| `A2_RETURN_GEOMETRY_DIAGNOSIS.md` | 可读诊断汇总报告 |
| `diagnosis_probes.json` | 29/29 PASS |
| `verdict.json` | 结论与绑定状态 |

## 边界

距离是几何邻近度而非回流路径长度/电感/阻抗/场量；`29ebc9cc` 段内缺口 `134.1199 mil` 与同参考层连续缺口链 `108.023 mil` 为不同统计口径（后者不跨换层合并），非数值冲突。不调用 `validate_solve_result`、不写 `solve_result.json`、不关闭 A3 或阶段 B。U2 `blocked`、waive ≠ closed、生产 HOLD、不排名、分差 null、`ABC_NOT_ADMITTED` 10 项阻断、`--require-ready` 退出 2、未提交未推送均不变。
