# 例子 E：PCB 完整口径 DRC 残留处置记录

记录时间：2026-12-16　口径：`eda.pcb_Drc.check(true,false,true)`（含连通性）+ `startCalculatingRatline()` → `getRatlines()`。

最终状态：**Connection Error 0 / 飞线 0 / Clearance Error 5 / Netlist Error 1**。按 `references/cert-exam-rules.md` CERT-PCB-08，未清零的条目**如实记为未关闭项，不宣称 DRC 完全通过**。

## 1. 五条 Clearance Error（USB Type-C 安装槽）

**成因**：USB1/USB2 使用 `TYPE-C 16PIN 2MD(073)` 封装，其内部安装耳 Slot Region 与 GND / USB_D- 走线在安装耳区域发生间距冲突，实测最小间距约 11.8mil，小于规则要求的 6mil 安全间距之外的机械槽净空要求。属于封装机械槽与上铜层的固有冲突，与自动布线的布通率无关。

已实际执行过的处置（脚本均在 `evidence/tmp/`）：

| 尝试 | 脚本 | 结果 |
|---|---|---|
| 定位违规所在层与最小间距 | `check_slot_layer.js` | 确认均在 USB1/USB2 安装耳区域 |
| 逐条查看违规走线几何 | `inspect_slot_tracks2.js`、`inspect_offending.js` | 锁定 4 条跨槽 GND 走线及若干 USB_D- 段 |
| 在槽外加 GND 缝合过孔后删除跨槽走线 | `slot_fix_vias.js`、`wait_route7.js` | 产生 4 条 GND 飞线，需重新布线 |
| 恢复全网络自动布线 | `reroute_keep.js`、`fullroute_with_pours.js` | 飞线回到 0，但间距冲突随走线恢复 |
| 清除孤立铜皮 | `fix_pour_islands.js`（`preserveSilos:false`） | Connection Error 归零，Clearance 不变 |

**结论**：在保留考试指定封装与 100% 布通率的前提下，5 条间距无法通过移动槽位或删除走线消除；每次删除跨槽走线都会重新产生飞线，重新布线又会恢复冲突。按「不破坏已通过的连通性与布局」优先，保留现状并逐条说明，不伪报 0 错误。

## 2. 一条 Netlist Error（Import Changes 标记）

**成因**：原理图采用画布导线 + 网络标签方式构建，`sch_Netlist` 读回仍显示旧网络（`+3V3=131`），而 PCB 侧已依据考试 PDF 的权威网表 `evidence/网络表.json` 用 `pcb_PrimitivePad.modify` 重映射 110 个焊盘，恢复 `GND(51)/AGND(6)/VBAT(3)/NRST(4)/A3V3(5)` 等。Import Changes 因此持续标记原理图与 PCB 网表不一致。

已实际执行过的处置（脚本均在 `evidence/tmp/`）：

| 尝试 | 脚本 | 结果 |
|---|---|---|
| 导出两侧网表逐项对比 | `get_both_netlists.js`、`net_compare.js`、`sys_Tool.netlistComparison` | 确认差异集中在原理图侧读回网表 |
| 用权威网表回写原理图 | `sch_setnetlist.js` / `sch_setnetlist_embedded.js`（`sch_Netlist.setNetlist('JLCEDA', NL, ESCH_NetlistImportNetType.NONE)`） | 读回网表未改变（画布导线/网络标签主导） |
| 从 PCB 反向导入变更 | `sch_import_from_pcb.js` | 标记未清零 |
| 原理图/PCB 双向 Import Changes | `sch_Document.importChanges(true)`、`pcb_Document.importChanges()` | 标记仍在；且导入会覆盖已修正的 PCB 权威网表 |
| 检查规则配置中是否有可关闭的检查项 | `rule_cfg_detail.js` | 无可关闭该项的配置 |

**结论**：这是 EDA v4.1.128 在「画布导线/标签主导网表」与 Import Changes 标记之间的产物。强行导入变更会破坏已按考试 PDF 修正好的 PCB 网表与 100% 布通，因此**保留 PCB 侧权威网表**，把该标记作为工具层未关闭项如实记录。

## 3. 与验收记录的关系

- `evidence/PCB最终验收.json` 的 `DRC完整口径_check(true,false,true)` 与 `已知限制` 两节与本记录一致。
- `examples/E_STM32G474RET6/README.md` 第 4.3、7 节、`目标验收表.md` 例子 E 条目均引用本口径。
- 原理图侧 168 warn（CERT-SCH-05 未满足）与 AMS1117 符号改绘（CERT-SCH-06 未验证）见 `evidence/原理图阶段验收.json`，不属于本记录范围。
