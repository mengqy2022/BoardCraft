# 例子 B · PCB 阶段状态报告（2026-12-13 22:10，布局迭代轮）

## 结论：布局阶段已收敛并留证；PCB 整体仍未通过验收门槛，未录制 PCB GIF

本轮按用户确认的 **A 方案（继续迭代）** 与用户给出的 PCB 流程「1 元器件布局 → 2 连线 → 3 布置板框/铺铜，且布局要考虑连线与板框整体大小」重做布局，并针对用户指出的「Y1 与 C5-C6 重叠、器件不得相互重叠、布局要按布线最小距离」补齐布局门禁。

**布局阶段已通过**：19 器件重排后，实体盒无重叠、异件间距 ≥40mil、全部在板框内缩 30mil 内；EDA 回读坐标确认，DRC **57 violations 全为 No Connection，0 间距错误**。

**PCB 整体仍未通过**：连线与铺铜未收敛（详见"未通过"），故**未合成 PCB 全程 GIF、未更新验收表为通过**。原理图阶段成果（20 器件/15 网名/DRC 0 error）不受影响。

## 已完成（真实、有证据）

| 步骤 | 状态 | 证据 |
|---|---|---|
| v3 规则路由 + 规则门禁 | 通过 | `evidence/pcb_inventory.json`、`pcb_route_layout.json`、`pcb_route_final.json`；`check_pcb_rule_gate.py` exit=0 |
| 原理图→PCB 导入、双层层叠确认 | 通过 | `importChanges` 返回 true；19 器件/102 焊盘/15 网名；`getAllLayers` 仅 Top(1)/Bottom(2) SIGNAL |
| 板框 | 已建且闭合 | 层 20（create 枚举），4 条线 100,-100→2300,-1500（2200×1400 mil）；`edaB_iter_pour4.js` 回读确认 |
| **布局间隙门禁（本轮新增）** | **通过** | `tools/design_checks.py::layout_clearance()`，19 器件 **0 项违规**；`evidence/布局间隙检查_布局v2.json`；全仓 34 tests OK |
| **布局 v2 重排** | **通过** | 19 器件按新坐标移动并 EDA 回读确认；`evidence/PCB迭代_布局v2_回读.json`、`evidence/PCB迭代_最终状态_DRC.json` |
| 布局阶段 DRC | **0 间距错误** | 57 violations 全为 No Connection（纯布局应有的未连接基线） |
| 工程快照备份 | 完成 | `录制工程快照/PCB迭代_拉开U1_20261213_2150/`（迭代前状态，7 文件） |

### 布局 v2 具体改动（按用户指出的缺陷）

用户指出「Y1 和 C5-C6 重叠了，元器件之间不要相互重叠，布局要考虑布线的最小距离」。用封装**实体盒**（非焊盘点）检测，首轮布局实际有 9 项违规：

- **实体重叠 3 处**：`C5 vs Y1`、`C6 vs Y1`（Y1 晶振本体 11.4×4.7mm≈449×185mil，C5/C6 压在其下沿）、`C8 vs U2`（焊盘仅差 9.4mil）
- **超出板框内缩边距 5 处**：J1、Y1、C5、R1、J2
- **通道不足 1 处**：`R2 vs U3` 仅 13mil（要求 ≥40mil）

另外按用户首个要求「先拉开 U1 和去耦电容」：原 C2/C3/C4 挤成 x=900 一竖列，正堵死 U1 左侧 12 个信号脚的逃线方向（DRC 热点集中在 U1 顶边 (1100,-900) 38 处、底边 (1100,-500) 41 处）。

新布局把三个去耦电容分散到 U1 上/下/右三边、各贴对应电源脚组（C2 (1050,-410) 贴上排 U1.35/36、C3 (1120,-980) 贴下排 U1.1/8/9、C4 (1470,-600) 贴右列 U1.23/24），**左侧 x≈983 整条让空**做信号逃线；Y1 移到 (400,-700)、C5/C6 移到 y=-900 完全错开；C8 与 U2、R2 与 U3 均拉开。

## 未通过 / 问题（真实记录，不掩饰）

1. **连线未收敛**：本轮按最小距离约束写了布线器 v2（20mil 网格、10mil 线宽、焊盘膨胀禁区、网络独占通道、双层分工），逐网 DRC 门禁只布通 3V3/5V 主干；实际落 EDA 后 72 段被原生分割/合并为 61 段，产生 **15 段悬空走线**，DRC 反而从 57 恶化到 68。**已如数回退**（含后续 3 条残留长段，多轮清理），当前回到 57 / 0 间距错误的干净布局。布线尝试只作过程记录，不留在交付工程。
2. **EDA 原生自动布线仍不可用**：新布局下重跑 `pcb_Document.autoRouting()` 返回 `success:false, totalNetsCount:15, successNetsCount:0, duration:0`，15 网全失败。半离线会话/实例限制。
3. **铺铜填充仍不可用**：已定位比上一轮更深的根因——`pcb_PrimitivePour.create` 需要 `IPCB_ComplexPolygon`（`createComplexPolygon` 产物），旧脚本一直传 `createPolygon` 的**单多边形**；改用正确类型、命令组、逐层重建、激活窗口后，`rebuildAllCopperRegions()` 仍恒返回 `[]`、`pcb_PrimitivePoured.getAll()` 为 0、`discretize()` 报 `Not implemented`。工程文件中存在历史成功填充（ticket 2295，路径覆盖板框内缩 120.4~2279.6 / -1479.6~-120.4），证明接口本身可用，但**当前会话的填充引擎无法触发**。18 个 GND 焊盘因此仍无法靠铺铜连通。
4. **PCB 画布渲染视图异常**：`getCurrentRenderedAreaImage` 返回的帧始终是器件挤在左上角的异常视图；已查明视图 API 坐标单位是 0.01inch（=mil/10），但 `zoomToRegion` 按正确量纲调用仍返回 true 而截图不变，属半离线会话画布刷新状态问题。`pcb_frames/P4_layout_v2.png` **仅作异常视图记录，不作为合格布局证据**；合格证据是坐标回读 JSON + DRC + 间隙检查。
5. **最终 DRC**：`evidence/PCB迭代_最终状态_DRC.json` 为 57 violations（全 No Connection、0 间距错误），即纯布局基线。这不是 PCB 通过，只是布局阶段无几何冲突。

## 根因判断（较上一轮更具体）

例子 B 为 19 器件（LQFP48 密脚 U1、SOP16 U3、8MHz 晶振）+ 15 网络双层板。U1 密脚 pitch 19.7mil 物理上不可能留出 40mil 通道，扇出必须用 5~6mil 细线分层，这与"布局为布线预留最小距离"形成硬约束；叠加半离线会话**自动布线引擎、铺铜填充引擎、画布渲染**三项不可用，手工/脚本布线难以在本环境收敛到 DRC 0 error。这是工具能力与例子复杂度的匹配问题，不是执行疏漏。布局门禁本身已解决用户指出的全部几何缺陷。

## 工程与证据位置

- 迭代前备份：`录制工程快照/PCB迭代_拉开U1_20261213_2150/`（7 文件）
- 迭代前基线：`evidence/PCB迭代_基线布局.json`、旧的 `evidence/PCB_DRC_当前未收敛.json`（177 violations，保留不改写）
- 布局 v2：`evidence/PCB迭代_布局v2_回读.json`、`evidence/PCB迭代_布局v2_DRC.json`、`evidence/布局间隙检查_布局v2.json`
- 最终状态：`evidence/PCB迭代_最终状态_DRC.json`（57 / 0 间距）
- 过程记录：`pcb_frames/P1_import.png`、`P2_layout.png`、`P3_routed.png`、`P4_layout_v2.png`（异常视图）
- 工具：`tools/design_checks.py::layout_clearance()`、`tests/test_design_capabilities.py`（全仓 34 tests OK）

> 未执行 PCB-V07 final 门禁、未合成 PCB GIF、未把验收表标为通过——这些以 DRC 0 error 为前提，当前不具备。
