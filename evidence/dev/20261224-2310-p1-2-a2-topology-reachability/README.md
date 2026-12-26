# A2 拓扑回流路径可达性分析（纯几何/拓扑，离线）

**判定**：`TOPOLOGY_REACHABLE_DIRECT_PROJECTION_DEGRADED_NOT_RETURN_PROOF`
**标记**：`GEOMETRY_TOPOLOGY_ANALYSIS_ONLY_NOT_EVIDENCE` · `NOT_EVIDENCE` · `NOT_FIELD_SOLVE` · `NOT_RETURN_CURRENT_PROOF` · `NOT_MEASUREMENT` · `DOES_NOT_CLOSE_A3_OR_STAGE_B`

## 一条命令复放

```bash
"D:/software/FreeCAD 1.1/bin/python.exe" -B runs/P0-Pulse-R2-BLUE/20261224-2310-p1-2-a2-topology-reachability/topology_reachability.py --self-test
```

- 无参数：生成 `topology_reachability.json` 与 `verdict.json`，`errors=[]` 退出 0；`--verify-only` 只读复核；`--self-test` 在隔离副本跑 **26/26 PASS**（13 正例 + 13 负例）。
- 唯一几何真源：`runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.json`（A2 冻结基线）。12 份只读 SHA 绑定，任一漂移即退出 1。不重跑 EDA、不解析铺铜多边形、不做场求解。

## 1. 做了什么

把 A2 已冻结的 5 段 BLUE 走线、2 个换层过孔、3 个近端 GND 缝合过孔和逐段参考铜覆盖比例，构造成两个可判定图模型：

- **信号链图**：端点坐标聚合为 junction，换层过孔依附于同坐标 junction，验证 BLUE 是否为单一简单路径、定位换层点与各层长度。
- **参考面图**：`GND_L1` / `GND_L2` 两个节点，A2 的 3 个 GND 缝合过孔为连通边（用户明示的双面 GND 铺铜 + 缝合过孔结构口径，登记为模型假设）。
- **直接投影覆盖统计**：逐段分级、加权覆盖率、缺口分布（分类阈值仅作分析分类，非 A3-4 收敛判据）。
- **点-线段距离矩阵**：从段坐标与过孔坐标独立复算 3 个 GND 过孔到 BLUE 铜的最短距离，与 A2 报值逐点核对；输出逐段最近缝合过孔与换层点最近缝合过孔距离。

## 2. 实测结果

### 信号链（6 junction，单一简单路径，无环）

开放端 `(1200,1237) → (1570,1514)`，5 段总长 `556.788888 mil = 14.142438 mm`，L1 `249.367532 mil` / L2 `307.421356 mil`。

| 换层过孔 | 坐标 (mil) | 累计位置 | 占比 | 层切换 |
| --- | --- | --- | --- | --- |
| `ffc409e3fd595bc0` | (1254,1414) | 199.367532 mil | 35.8067% | L1 → L2 |
| `34a9432b9ba7d60f` | (1520,1514) | 506.788888 mil | 91.0199% | L2 → L1 |

### 逐段直接投影覆盖（对面层 GND 铜）

加权覆盖率 **0.522903**，缺口占比 **0.477097**，总缺口 `265.6422 mil ≈ 6.747317 mm`（A2 报 6.747318 mm，逐段四舍五入差 1e-6 mm）。

| BLUE 段 | 信号层 → 参考层 | 覆盖率 | 缺口 (mil) | 最近 GND 缝合过孔 (mil) | 分类 |
| --- | --- | --- | --- | --- | --- |
| `fa009a02` | L1 → GND_L2 | 0.625203 | 46.1000 | 74.0000 (`35636d88`) | DIRECT_PARTIAL |
| `0fc33c36` | L1 → GND_L2 | 0.564905 | 33.2271 | 76.6551 (`35636d88`) | DIRECT_PARTIAL |
| `29ebc9cc` | L2 → GND_L1 | **0.192049** | **134.1199** | 147.8513 (`35636d88`) | **DIRECT_WEAK** |
| `abf926da` | L2 → GND_L1 | 0.815462 | 26.0977 | 279.7320 (`ec93c9d8`) | DIRECT_PARTIAL |
| `ceec212c` | L1 → GND_L2 | 0.478046 | 26.0977 | 415.0301 (`ec93c9d8`) | DIRECT_PARTIAL |

分类统计：`DIRECT_CONTINUOUS 0` / `DIRECT_PARTIAL 4` / `DIRECT_WEAK 1`。最长缺口段 `29ebc9cc` 占缺口总长 **50.49%**。

### GND 缝合过孔与换层点距离

3 个 GND 过孔到 BLUE 铜的点-线段最短距离独立复算结果 `74.0 / 111.8258 / 130.8014 mil`，与 A2 报值 **逐点一致**。

| 换层点 | 最近 GND 缝合过孔 | 距离 (mil) |
| --- | --- | --- |
| V1 (1254,1414) | `35636d88` (1126,1340) | 147.8513 |
| V2 (1520,1514) | `ec93c9d8` (1305,1159) | 415.0301 |

两个信号换层点附近均无紧邻 GND 缝合过孔；这是可判定的几何线索，不代表回流已经或没有走某条路径。

## 3. 综合判定与口径

| 维度 | 判定 | 依据 |
| --- | --- | --- |
| 参考面缝合拓扑 | `CONNECTED_1_COMPONENT_MODEL_ASSUMPTION` | 两面 GND 铺铜经 3 个缝合过孔连通（用户结构口径的模型假设） |
| 直接投影连续性 | `DEGRADED` | 加权覆盖 52.2903%，5 段无一段 FULL，S3 仅 19.2049% |
| BLUE 专用回流过孔 | `NONE_PROVEN` | 2 个 BLUE 过孔均非 GND；3 个 GND 过孔 `proven_return_for_blue=false`；基线 `loops_mentioning_blue=[]` |
| 总体 | `TOPOLOGY_REACHABLE_DIRECT_PROJECTION_DEGRADED_NOT_RETURN_PROOF` | 上述三项并列 |

**五条解释边界**：
1. 参考面 1 个连通分量只表示拓扑相连，不证明高频回流或低阻抗。
2. A2 未记录缺口落在每段的具体哪一端，故不推断换层点或过孔处是否位于缺口内。
3. 点到线段距离是几何最近距离，不等于回流路径长度、回路电感或回流阻抗；**不构造绕行代价/路径长度代理量**。
4. 3 个 GND 过孔只是候选参考，未证明为 BLUE 专用回流过孔。
5. 不调用 `validate_solve_result`、不写 `solve_result.json`、不产生场量、不关闭 A3 或阶段 B。

## 4. 交付文件与红线

| 文件 | 内容 |
| --- | --- |
| `topology_reachability.py` | 只读构建 + 12 份 SHA 绑定 + 图/几何分析 + 红线校验 + 26 探针 |
| `topology_reachability.json` | 完整结构化结果（`analysis_sha256=57c899f11f0d28376c073e452362108517a95fe6cb71f408a37fdde422e7c7da`） |
| `verdict.json` | 结论与绑定状态 |
| `topology_probes.json` | 26/26 PASS |

**未改**：A2 几何/verdict、PCB、BLUE 基线、契约、preflight、A3/B 骨架、A3-4 锁、总准入、`p1_readiness`、正式 `.sif` 模板、主线 CAM 归档与 `cam.json`、上轮演练目录。状态不变：U2 仍 `blocked`、waive ≠ closed、生产 HOLD、不排名、分差 null、`ABC_NOT_ADMITTED` 10 项阻断、`--require-ready` 退出 2、未提交未推送。
