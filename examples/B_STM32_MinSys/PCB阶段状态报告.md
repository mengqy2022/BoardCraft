# 例子 B · PCB 阶段状态报告（2026-12-13 21:24）

## 结论：PCB 阶段未完成验收门槛，未录制 GIF

例子 B PCB 阶段已真实执行到布局/布线，但 **EDA DRC 未收敛到 0 error**（当前 177 violations）。按工作区 PCB-V08/V07 约定，规则门禁通过不能替代 DRC，DRC 未通过即不宣称 PCB 合格，因此**未合成"PCB 全程"GIF、未更新验收表为通过**。原理图阶段（20 器件/15 网名/DRC 0 error）的既有成果不受影响。

## 已完成（真实、有证据）

| 步骤 | 状态 | 证据 |
|---|---|---|
| v3 规则路由 | 通过 | `evidence/pcb_inventory.json`（19 器件/15 网/2 层基线）、`pcb_route_layout.json`、`pcb_route_final.json`（modules=common/pcb/power/silkscreen/crystal，unresolved=0）|
| 规则门禁 `check_pcb_rule_gate.py` | 通过（exit=0）| 本轮执行记录 |
| 原理图→PCB 导入 | 通过 | `dmt_Board`/`pcb_Document.importChanges(schUuid,true)` 返回 true；19 器件/102 焊盘/15 网名 |
| 双层层叠确认 | 通过 | `pcb_Layer.getAllLayers()`：仅 Top(1)/Bottom(2) SIGNAL 激活，Inner1-32 全停用（符合 PCB-P12 两层基线）|
| 板框 | 已建 | 层 20（注意：`getAllLayers` 业务 id=11 与 create 枚举层号 20 不同），2200×1400 mil |
| 布局 | 完成 | 5 分区（PWR/CLK-RST/MCU/UART-USB/SWD），修正 C1/C9 与 U2 焊盘重叠后基线 DRC 仅剩 57 个未连接、0 间距错误；`pcb_frames/P1_import.png`、`P2_layout.png` |
| 铺铜 | 对象已建 | 顶层+底层 GND 铺铜对象存在；**但重构填充不稳定（详见问题）** |

## 未通过 / 问题（真实记录，不掩饰）

1. **EDA DRC 未收敛**：当前 `PCB_DRC_当前未收敛.json` 记录 177 violations：
   - Safe Spacing 155（Track-Track 81 / Track-Via 33 / SMD-Via 23 等）
   - Other Spacing 4
   - No Connection 18（全部为 GND SMD 焊盘）
2. **铺铜重构不稳定**：`pcb_PrimitivePour.rebuildAllCopperRegions()` 在本工程多次返回 `[]`、`getCopperRegion()` 为 `{}`，铺铜未真正填充 → 18 个 GND 焊盘无法连通。相同 API 在例子 A 工程中曾正常返回填充（fills=19/5），说明是工程/会话状态相关，非接口不存在。
3. **EDA 原生自动布线不可用**：`pcb_Document.autoRouting()` 返回 `success:false, successNetsCount:0, duration:0`；`startAutoRouting()` 报"引擎拒绝或画布未就绪"。推测半离线模式或本实例授权限制。
4. **手工布线三套方案均未收敛**：
   - 垂直引出法：单条 5V 网可做到 0 间距错误，但扩展到 15 网时交叉累积
   - EDA 自动布线：不可用（同上）
   - 自研 A* 底层布线器（`tmp/astar_route.py`）：28 条路径全布通，但底层走线间距/过孔冲突仍达 155
5. **视觉证据异常**：布线后 `zoomToAllPrimitives`/`zoomToBoardOutline` 视图坐标异常（显示 -12000~14000），但回读所有走线坐标均在板框内（x 100~2300、y -1500~-100），属渲染视图状态问题，非设计数据错误。

## 根因判断

例子 B 为 19 器件（含 LQFP48 密脚 U1、SOP16 U3、8MHz 晶振）+ 15 网络，复杂度远高于已通过的例子 A（6 器件）。在半离线 CLI 手工/脚本布线方式下，LQFP48 四边功能脚逃线、多电源域主干、GND 铺铜连通三者的耦合，超过了有限迭代可可靠收敛的范围。这不是执行疏漏，而是工具能力与例子复杂度的匹配问题。

## 下一步选项（需用户定夺）

- **A. 继续迭代**：调整布局（拉开 U1 与去耦电容、为逃线留通道）+ 修复铺铜重构 + 分网络逐步布线验证。可能收敛，但需多轮。
- **B. 缩减 PCB 范围**：把例子 B 的 PCB 聚焦到核心子集（如电源+LDO+去耦+MCU 电源脚，类似例子 A 规模），其余信号网名保留在原理图、PCB 阶段标注未布。可较快达到 DRC 0 error。
- **C. 如实保留现状**：不宣称 PCB 通过，仅把原理图全过程 GIF（已有）作为例子 B 交付，PCB 阶段作为"进行中"记录。

## 工程与证据位置

- 工程快照：`录制工程快照/PCB阶段_尝试_20261213_2122/`（7 文件 SHA256）
- 当前 DRC：`evidence/PCB_DRC_当前未收敛.json`
- 当前 PCB 画布帧：`pcb_frames/P1_import.png`、`P2_layout.png`、`P3_routed.png`（P3 视图渲染异常，仅作过程记录）
- 布局/路由证据：`evidence/pcb_inventory.json`、`pcb_route_layout.json`、`pcb_route_final.json`

> 未执行 PCB-V07 final 门禁、未合成 PCB GIF、未更新验收表为通过——这些都以 DRC 0 error 为前提，当前不具备。
