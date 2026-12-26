# 候选点放置可行性细化（只读静态几何，2026-12-25 13:00）

## 口径与边界

- 针对 192 个「中心严格位于 L1/L2 两面 GND 铺铜内」的假设性缝合过孔候选，补充只读静态几何可行性检查：**最近 3 / 30 mil 并列前 5 + 双目标贪心 6 步选点**（去重 9 点）逐项详表，以及全量 192 点筛查统计。
- 假设新增过孔几何 = 冻结 PCB 实测统一值 `24.0 mil 盘 / 12.0 mil 孔`；阈值来自冻结 `PCB1.epcb2` 自身 `RULE` 字段（异网铜默认 `6.0 mil`、异网孔 `11.811 mil`、热焊盘环带间隙 `10.0 mil`、焊盘阻焊膨胀 `2.0 mil`），**并用现有 3 个 GND 缝合过孔做基线校准**：基线自身不满足的项（整盘铺铜覆盖、热焊盘环带、U2 本体下打孔）一律降为信息性诊断，不作硬门禁；同网 GND 接触不计违规。
- **单位口径披露**：`RULE` 的 `unit` 字段写 `mm`，但 `defRadius=12.0079 / defInner=6.0039` 与实测 `24/12 mil` 盘孔半径逐一对应（差 0.0079 mil），故按 mil 解释；不据此声称板厂最小间距/阻焊桥能力已确认。
- **硬门禁（6 项，基线 3/3 通过）**：H1 异网盘-物理焊盘、H2 异网盘-现有过孔盘、H3 异网孔-孔、H4 异网盘-铜线、H5 盘-NPTH 孔、H6 整盘在板框内。
- **信息性诊断（9 项）**：两面铺铜中心覆盖、整盘 12 mil 覆盖、22 mil 热焊盘环带、到两面铜边界距离、异网阻焊开窗桥接、元件保守本体、螺丝头禁布圆、20 mil 内丝印提示、板边 10 mil 提示。
- 判定 `HYPOTHETICAL_PLACEMENT_FEASIBILITY_GEOMETRY_ONLY_NOT_EVIDENCE`：不写回 PCB、不重铺铜、不跑 EDA、不冒充板厂 DRC/DFM、不证明回流、不声称覆盖率提升。

## 复放

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
D="D:/workplace/workplace_Embedded/runs/P0-Pulse-R2-BLUE/20261225-1300-p1-2-a2-candidate-placement-feasibility"
"$PY" -B "$D/placement_feasibility.py"            # 重建 JSON / MD / verdict
"$PY" -B "$D/placement_feasibility.py" --self-test # 18 正例 + 9 负例 = 27/27 PASS
"$PY" -B "$D/placement_feasibility.py" --verify-only
```

只读绑定 10 份文件 SHA（`bindings_sha256`），复用 `stitching_sensitivity.candidate_vias` 与 `load_pours` 同源解析；探针 **27/27 PASS**。

## 关键结果

- 重点 9 点中：**`HYP_395` / `HYP_412` / `HYP_128` / `HYP_102` / `HYP_194` / `HYP_355` 通过 6 项硬门禁**；**`HYP_411`（两目标共同关键点，异网盘-线 4.213 < 6.0 mil）、`HYP_354`（异网盘-过孔 3.255 < 6.0 mil）、`HYP_189`（异网盘-线 2.390 < 6.0 mil）硬门禁失败**。
- 全量 192：**167/192 硬门禁通过，25/192 失败**（失败项 H4 异网走线 21、H1 异网焊盘 3、H2 异网过孔 1）；整盘 12 mil 两面铜内 **90/192**，22 mil 热焊盘环带两面铜内 **73/192**，异网阻焊开窗不桥接 **192/192**。
- 重点 9 点均未满足「整盘两面铜 + 热焊盘环带」完整覆盖（静态铺铜挖空/边界效应），与现有 3 个 GND 过孔 L1 0/3 的基线表现一致。
