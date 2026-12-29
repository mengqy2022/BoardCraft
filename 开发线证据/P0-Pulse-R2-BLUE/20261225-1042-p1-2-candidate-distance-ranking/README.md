# 192 个假设性缝合过孔候选点：按距离排序并标出最近 3 个

**判定**：`HYPOTHETICAL_GEOMETRY_DISTANCE_RANKING_ONLY_NOT_EVIDENCE`
**标记**：`NOT_EVIDENCE` · `NOT_FIELD_SOLVE` · `NOT_RETURN_CURRENT_PROOF` · `NOT_DRC_OR_DFM_APPROVAL` · `DOES_NOT_MODIFY_PCB_OR_CLOSE_A3_OR_STAGE_B`
**探针**：`28/28 PASS`（18 正例 + 10 负例/边界）

## 距离口径（先说明再计算）

普通多层板中，BLUE 信号在 V1 `(1254,1414)`、V2 `(1520,1514)` 换层时，回流电流须从 L1 参考面跳到 L2 参考面；缝合过孔的价值在于缩短换层点处的跨层跳转距离。故主排序距离取：

`nearest_layer_change_mil = min(d_V1_mil, d_V2_mil)`（欧氏距离，mil）

- 到 BLUE 走线中心线的距离只反映沿线邻近度，不等于换层回流距离；
- 到现有 3 个 GND 过孔的距离只用于 ≥24 mil 几何不相交约束，并非越近越好；
- 两者仅作辅助对照列/辅助视图，不参与主排序。

**并列规则**：主距离升序 → `d_V2_mil` 升序（V2 基线 `415.0301 mil` 远差于 V1 `147.8513 mil`，是 minimax 瓶颈，优先改善最差换层点）→ `d_V1_mil` → 坐标升序，保证确定性。

## 最近 3 个

| 排名 | ID | 坐标 (mil) | 最近换层点 | 距离 (mil) | d_V2 (mil) |
| --- | --- | --- | --- | --- | --- |
| ★ 1 | `HYP_395` | `(1498.7868, 1535.2132)` | V2 | **30.0000** | 30.0000 |
| ★ 2 | `HYP_411` | `(1520.0000, 1484.0000)` | V2 | **30.0000** | 30.0000 |
| ★ 3 | `HYP_412` | `(1520.0000, 1544.0000)` | V2 | **30.0000** | 30.0000 |

最小距离 `30.0000 mil` 上共有 **5 个并列点**（来自 30 mil 最小法向偏移）：V2 侧 `HYP_395 / HYP_411 / HYP_412` 与 V1 侧 `HYP_128 (1254.0,1444.0)`、`HYP_102 (1232.7868,1435.2132)`；按瓶颈优先规则取 V2 侧 3 个进入前 3，V1 侧两点在报告中完整披露。`HYP_411 (1520.0,1484.0)` 同时是上一轮两种贪心目标的共同关键点。

## 一条命令复放

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
"$PY" -B "D:/workplace/workplace_Embedded/runs/P0-Pulse-R2-BLUE/20261225-1042-p1-2-candidate-distance-ranking/distance_ranking.py"
"$PY" -B "D:/workplace/workplace_Embedded/runs/P0-Pulse-R2-BLUE/20261225-1042-p1-2-candidate-distance-ranking/distance_ranking.py" --self-test
```

复用 `20261225-0910` 的 `candidate_vias` 与 `load_pours`（7 份只读 SHA 绑定，同源铺铜口径），得到 485 个几何不相交候选中 **192** 个两面 GND 铜内可行点，逐行复算距离并校验排序单调性、并列披露、绑定与红线；自检含 10 类负例（换位、距离篡改、缺行、可行性标记篡改、绑定漂移、标记剥离、top3 标记篡改、禁止措辞、换层点锚点替换、并列规则打破）。

## 交付文件

| 文件 | 内容 |
| --- | --- |
| `distance_ranking.py` | 口径说明 + 只读复算 + 192 行排序 + 28 探针 |
| `candidate_ranking.json` | 完整 192 行排序、最近 3 个、并列组、辅助口径对照、绑定 SHA |
| `CANDIDATE_RANKING.md` | 全量 192 行可读表，★ 标出最近 3 个 |
| `ranking_probes.json` | 28/28 PASS |
| `verdict.json` | 结论与绑定状态 |

## 边界

候选点为假设性位置，不写回 PCB、不重铺铜、不跑 EDA、不验证 DRC/DFM/电气连接；新增缝合过孔不改变已铺铜多边形，覆盖 `0.522903` 不变、不声称覆盖率提升；距离是几何邻近度而非回流路径长度/电感/阻抗/场量。状态不变：U2 `blocked`、waive ≠ closed、生产 HOLD、不排名、分差 null、`ABC_NOT_ADMITTED` 10 项阻断、`--require-ready` 退出 2、未提交未推送。
