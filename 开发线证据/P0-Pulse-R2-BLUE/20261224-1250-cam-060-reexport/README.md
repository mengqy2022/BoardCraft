# 当前版一键 CAM/Gerber 重导出与 USB1 槽孔 0.60 mm 命令复核

**日期**：2026-12-24 12:50–12:55
**结论**：`CAM_060_REEXPORT_SLOT_CHECK_PASS`
**范围**：用当前版 EDA 真调「一键导出」重出 CAM/Gerber 包，按**主线 PCB 实测槽宽**逐项复核 `Drill_PTH_Through.DRL` 的槽钻刀与 4 条 `G85` 槽命令。不覆盖改版前归档、不改 `cam.json`、不解除生产 HOLD。

## 1. 为什么做

主线合入（11:32）后，PCB 的 USB1 外壳 4 槽已是 `0.60×1.20 mm`，但 `Pulse_R2_Review.zip` 仍是改版前一键 CAM 归档：其 `Drill_PTH_Through.DRL` 为 `T02C0.50000`、`G85` 刀程 0.70 mm。`project_gate.py --recompute` 通过是因为 `pulse_geometry.fabrication()` 只校验钻孔**计数**、`G85` 数量 = 4、NPTH 直径、泪滴与丝印，**不校验槽钻刀直径**——离线几何链通过不等于制造级导出已随新槽宽重录。本轮补上这一环的可判定复核。

## 2. 方法（真实 EDA，非仿真/复算）

`cam_reexport.py` 复用 `live_pulse` 的隔离 headless 会话机制：把主线工程 4 个文件（`.eprj3` / `Main.ecfg` / `P1.esch2` / `PCB1.epcb2`）复制到临时目录 → `lceda-pro open --headless` → 激活 PCB 文档 → 真调 `eda.pcb_ManufactureData.getGerberFile("Pulse_R2_Review_060")`（默认参数与编辑器「导出 PCB 制版文件」弹窗的一键导出一致）→ base64 回传落盘 → `session close --destroy`。工具 `JLCEDA Pro 4.1.128.eafc08c8`，UTC `2026-12-24T04:54:00+00:00`。

**复核闭环**：`epcb2` record stream 中 4 个 `PAD.hole.height` 实测（23.622 mil = 0.6000 mm）与 `hole.width`（47.2441 mil = 1.20 mm）是唯一依据；导出包 `DRL` 的刀具表与 `G85` 坐标是实测对象；不硬编码期望值。

## 3. 复核结果（可判定部分）

| 项 | 改版前归档 | 本次重导出 | 依据 |
|---|---|---|---|
| 槽钻刀 `T02` | `C0.50000` | **`C0.60000`** | PCB `hole.height` 23.622 mil = 0.6000 mm |
| `G85` 条数 | 4 | 4 | USB1 四槽 |
| `G85` 刀程 | 0.70 mm | **0.60 mm** | 钻刀 + 刀程 = 槽长 1.20 mm |
| 槽长 | 1.20 mm | 1.20 mm | PCB `hole.width` 47.2441 mil |
| 槽心坐标 | `8.2016` 等 4 处 | **完全一致**（Δ = 0） | 两端各内缩 0.05，槽心不动 |
| `T01` / `T03` | 0.30480 / 1.10002 | 一致 | 非槽钻刀不变 |
| NPTH / Via 刀具与孔数 | `T01C3.20000` 4 孔 / `T01C0.30480` 48 孔 | 一致 | 结构性稳定 |
| 成员集合 | 15 | 15 | 无增删 |
| Gerber 格式 | `%FSLAX45Y45*%` / `%MOMM*%` / `M02*` | 一致 | 7 层逐层核 |

`--self-test` **9/9 PASS**：合成 0.60 正例、期望值来自 PCB、拒绝旧 0.50 归档、拒绝 PCB 几何回退、拒绝少 `G85`、拒绝错刀具直径、拒绝 NPTH 刀具变更、拒绝槽心移动、拒绝成员集合变化。合成夹具仅在内存，标注非物理、不落盘。

## 4. 诚实边界：zip 字节不可复现

新旧归档 15 个成员中仅 `PCB下单必读.txt` 字节相同，**其余 14 个 SHA 全变**。原因是一键导出含生成时间戳（`EasyEDA Pro Client v4.1.128, 2026-12-24 12:53:59`）且临时副本 `rebuildAllCopperRegions` 重铺铜非确定；此前三次 headless 运行的 GBL SHA 各不相同已是同一观察。

**因此**：本轮可判定的是钻孔刀具表 / `G85` 槽命令 / 槽心 / 孔数 / Gerber 格式，**不是**导出包字节可复现性；本包不登记为「可复现的制造级导出」，也不替换主线 `Pulse_R2_Review.zip` 或 `evidence/cam.json`（其 `hashes.Drill_PTH_Through.DRL` 仍对应旧 0.50 槽宽归档）。要把制造级导出正式换成当前版，须由提交人按正式流程更新归档、`cam.json` 与全链基线并复放门禁，属正式测试/放行环节。

## 5. 状态不变

生产 HOLD、不排名、分差 null、U2 `blocked`、U3 待样件实测、阶段 A/B/C 10 项阻断、`--require-ready` 退出 2、`effective_uf` 全 null、未提交未推送，均不变。未改契约 / `preflight.json` / 5 槽 / 主线 PCB 与归档 / `cam.json` / 工具源码 / 全局 Skill / 安全策略，未代签 attestation。

## 6. 一键复放

~~~sh
PY="D:/software/Programming/python.exe"  # 3.14 + PYTHONPATH=E:/Temp/BoardCraftGeometry
"$PY" -B runs/P0-Pulse-R2-BLUE/20261224-1250-cam-060-reexport/cam_reexport.py --self-test
"$PY" -B runs/P0-Pulse-R2-BLUE/20261224-1250-cam-060-reexport/cam_reexport.py --verify-only
~~~

`--verify-only` 只复核已落盘的 `Pulse_R2_Review_060.zip`，不调 EDA；不带参数会拒绝重跑（导出包已存在）。

## 7. 目录文件

`cam_reexport.py`（可复跑导出 + 复核 + 自检）、`Pulse_R2_Review_060.zip`（真实一键导出，215,207 B）、`cam_slot_check.json`（完整复核报告）、`cam_reexport_probes.json`（9 项探针）、`verdict.json`（机器结论）、`README.md`。

**下一步仍按 SOP**：① 板厂回函 + 签署原件入 `inbox/U2/`（不得代签）；② 正式测试时由提交人更新制造级归档与 `cam.json`；③ 之后才按 SOP 第①步（U2）→ 第③步（阶段 A）推进。
