# 假设性 GND 缝合过孔候选点放置可行性细化

> 判定：`HYPOTHETICAL_PLACEMENT_FEASIBILITY_GEOMETRY_ONLY_NOT_EVIDENCE` — 只读静态几何检查，不写回 PCB、不重铺铜、不跑 EDA/DRC/DFM，不证明回流，不声称覆盖率提升。

## 阈值来源与基线校准

- 阈值来源：冻结 PCB1.epcb2 的 RULE 字段（设计侧自述值，非板厂书面规则）。假设新增过孔盘/孔 = `24.0 / 12.0 mil`。
- 异网铜默认间距 `6.0 mil`、异网孔间距 `11.811 mil`、热焊盘环带间隙 `10.0 mil`、焊盘阻焊膨胀 `2.0 mil`。
- 单位口径：RULE 记录 unit 字段为 mm，但 defRadius=12.0079 / defInner=6.0039 与实测过孔 24/12 mil 的半径逐一对应（差 0.0079 mil），故本脚本按 mil 解释这些数值；不据此声称板厂最小线宽/间距/阻焊桥能力已获书面确认。
- 基线校准：现有 3 个 GND 缝合过孔在 6 项硬门禁上 **3/3 全部通过**；整盘铺铜覆盖（L1 0/3）、热焊盘环带（L1 0/3）与 U2 本体下打孔（2/3）等基线自身不满足项一律降为信息性诊断，不作硬门禁。同网（GND）接触不计违规。

## 重点候选逐项结果（最近 3 / 并列前 5 + 双目标贪心选点）

| ID | 坐标 (mil) | 来源 | 硬门禁 | 分级 | 异网盘-焊盘 | 异网盘-过孔 | 异网孔-孔 | 异网盘-线 | 整盘两面铜 | 22 mil 环带 |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| HYP_395 | `(1498.7868, 1535.2132)` | RANK_TOP1 | PASS | `HARD_GATES_PASS_CENTER_POUR_ONLY` | 43.845 | 6.000 | 18.000 | 13.000 | False/False | False/False |
| HYP_411 | `(1520.0000, 1484.0000)` | RANK_TOP2,MINIMAX_LAYER_CHANGE_STEP3,MINIMAX_ROUTE_COVERAGE_STEP2 | FAIL | `HARD_GATES_FAIL` | 24.839 | 6.000 | 18.000 | 4.213 | False/False | False/False |
| HYP_412 | `(1520.0000, 1544.0000)` | RANK_TOP3 | PASS | `HARD_GATES_PASS_CENTER_POUR_ONLY` | 24.839 | 6.000 | 18.000 | 13.000 | False/False | False/False |
| HYP_128 | `(1254.0000, 1444.0000)` | RANK_TOP4 | PASS | `HARD_GATES_PASS_CENTER_POUR_ONLY` | 165.757 | 6.000 | 18.000 | 13.000 | False/False | False/False |
| HYP_102 | `(1232.7868, 1435.2132)` | RANK_TOP5 | PASS | `HARD_GATES_PASS_CENTER_POUR_ONLY` | 156.489 | 6.000 | 18.000 | 9.569 | False/False | False/False |
| HYP_194 | `(1293.0588, 1444.0000)` | MINIMAX_LAYER_CHANGE_STEP2 | PASS | `HARD_GATES_PASS_CENTER_POUR_ONLY` | 172.937 | 25.256 | 37.252 | 13.000 | True/False | False/False |
| HYP_354 | `(1445.4535, 1481.8799)` | MINIMAX_LAYER_CHANGE_STEP1 | FAIL | `HARD_GATES_FAIL` | 98.059 | 3.255 | 15.253 | 6.454 | False/False | False/False |
| HYP_189 | `(1290.9607, 1309.5393)` | MINIMAX_ROUTE_COVERAGE_STEP3 | FAIL | `HARD_GATES_FAIL` | 53.280 | 86.807 | 98.807 | 2.390 | False/False | False/False |
| HYP_355 | `(1447.8799, 1399.4535)` | MINIMAX_ROUTE_COVERAGE_STEP1 | PASS | `HARD_GATES_PASS_CENTER_POUR_ONLY` | 132.482 | 49.275 | 61.272 | 13.000 | True/False | True/False |

## 全量 192 点筛查统计

- 硬门禁通过 **167/192**，失败 **25/192**；分级：`{"HARD_GATES_FAIL": 25, "HARD_GATES_PASS_CENTER_POUR_ONLY": 77, "HARD_GATES_PASS_FULL_POUR": 17, "HARD_GATES_PASS_FULL_POUR_AND_SPOKE": 73}`。
- 硬门禁失败项分布：`{"H4_foreign_track_clearance": 21, "H2_foreign_via_pad_clearance": 1, "H1_foreign_pad_clearance": 3}`。
- 整盘 12 mil 两面铜内 **90/192**；22 mil 热焊盘环带两面铜内 **73/192**；异网阻焊开窗不桥接 **192/192**。

## 重点失败与信息性提示明细

- **HYP_395**：硬门禁失败[无]；最近对象 盘-焊盘 `R8.1`、盘-过孔 `VIA[47]`、盘-线 `LINE[197]`；盘到铺铜边界 L1/L2 `0.0` / `0.0` mil；阻焊到异网开窗 `41.8454` mil；本体最近 `57.3423` mil；丝印邻近 0 条。
- **HYP_411**：硬门禁失败[H4_foreign_track_clearance=4.213<6.0]；最近对象 盘-焊盘 `R8.1`、盘-过孔 `VIA[47]`、盘-线 `LINE[197]`；盘到铺铜边界 L1/L2 `0.0` / `0.0` mil；阻焊到异网开窗 `22.8398` mil；本体最近 `37.7321` mil；丝印邻近 0 条。
- **HYP_412**：硬门禁失败[无]；最近对象 盘-焊盘 `R8.1`、盘-过孔 `VIA[47]`、盘-线 `LINE[197]`；盘到铺铜边界 L1/L2 `0.0` / `0.0` mil；阻焊到异网开窗 `22.8398` mil；本体最近 `37.7321` mil；丝印邻近 0 条。
- **HYP_128**：硬门禁失败[无]；最近对象 盘-焊盘 `U2.28`、盘-过孔 `VIA[46]`、盘-线 `LINE[195]`；盘到铺铜边界 L1/L2 `0.0` / `0.0` mil；阻焊到异网开窗 `163.757` mil；本体最近 `171.8831` mil；丝印邻近 0 条。
- **HYP_102**：硬门禁失败[无]；最近对象 盘-焊盘 `U2.28`、盘-过孔 `VIA[46]`、盘-线 `LINE[147]`；盘到铺铜边界 L1/L2 `0.0` / `0.0` mil；阻焊到异网开窗 `154.4889` mil；本体最近 `149.0552` mil；丝印邻近 0 条。
- **HYP_194**：硬门禁失败[无]；最近对象 盘-焊盘 `U2.28`、盘-过孔 `VIA[46]`、盘-线 `LINE[196]`；盘到铺铜边界 L1/L2 `4.9209` / `0.0` mil；阻焊到异网开窗 `170.937` mil；本体最近 `207.0761` mil；丝印邻近 0 条。
- **HYP_354**：硬门禁失败[H2_foreign_via_pad_clearance=3.255<6.0]；最近对象 盘-焊盘 `R8.1`、盘-过孔 `VIA[10]`、盘-线 `LINE[157]`；盘到铺铜边界 L1/L2 `0.0` / `0.0` mil；阻焊到异网开窗 `96.0606` mil；本体最近 `111.4794` mil；丝印邻近 0 条。
- **HYP_189**：硬门禁失败[H4_foreign_track_clearance=2.390<6.0]；最近对象 盘-焊盘 `U2.28`、盘-过孔 `VIA[46]`、盘-线 `LINE[153]`；盘到铺铜边界 L1/L2 `0.0` / `0.0` mil；阻焊到异网开窗 `51.2797` mil；本体最近 `88.5393` mil；丝印邻近 0 条。
- **HYP_355**：硬门禁失败[无]；最近对象 盘-焊盘 `R8.1`、盘-过孔 `VIA[10]`、盘-线 `LINE[197]`；盘到铺铜边界 L1/L2 `35.1715` / `0.0` mil；阻焊到异网开窗 `130.4843` mil；本体最近 `142.7392` mil；丝印邻近 0 条。

## 解释边界

- 此为假设性位置的静态几何可行性细化，不是回流路径证明，不声称覆盖率提升，也不构成 EDA/板厂 DRC/DFM 批准。
- 阈值取自冻结 PCB 的 RULE 设计侧自述值，单位为 mil 口径推断；板厂实际最小间距、阻焊桥、孔环与热焊盘能力未获书面确认（U2 blocked）。
- 新增过孔不改变既有铺铜多边形；整盘/热焊盘环带检查反映的是当前静态铺铜挖空状态，不是重铺铜后的结果。
- 丝印仅做粗略矩形邻近提示，未做字体字形精确展开；元件本体为保守包围盒估计。
