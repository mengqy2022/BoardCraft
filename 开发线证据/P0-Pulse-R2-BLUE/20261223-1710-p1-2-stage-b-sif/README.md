# P1-2 A3-4 求解器锁定 + 阶段 B 参数化 .sif 模板（开发线离线前置）

状态：`TEMPLATE_READY_NOT_SOLVED`。**未执行场求解、未产出任何场量、未证明 BLUE 回流。**

## 交付物

| 文件 | 内容 |
| --- | --- |
| `stage_b_sif.py` | 只读绑定校验 + A3-4 锁定记录构建 + 两档 `.sif` 模板生成 + 校验器 + 自测/拒解探针 |
| `a3_4_lock.json` | A3-4 锁定记录（求解器版本/二进制 SHA/GPL-2.0/输入格式/两档网格/明示收敛容差/来源绑定） |
| `sif/coarse/case.sif`、`sif/fine/case.sif` | 参数化 `.sif` 模板，各 20 个 `<REQUIRED_A1_*>` / `<REQUIRED_A3_*>` 占位符，无任何物理数值 |
| `sif_template_manifest.json` | 模板 SHA、占位符计数、全链 SHA 绑定、状态与边界 |
| `sif_template_probes.json` | 14/14 探针（含绑定漂移、猜测物理值、零容差、未锁求解器等负例） |
| `sif_refusal_check.json` | 隔离目录真实调用 `ElmerSolver.exe` 拒解实证：退出 1、`result_files=[]` |

## A3-4 锁定口径

- **已锁定（工具链与数值方法预设）**：`ElmerSolver 26.2-main (Rev: b9ae2cf, Compiled: 2026-12-23)`，本地源码
  `依赖/elmerfem-release-26.2.1.tar.gz`（SHA `72980985…`）编译，二进制 SHA `5c482392…`，许可 `GPL-2.0`
  （`LICENSE.md` 核实）；官方 `AnalyticalTest` 相对误差 `2.185219e-08`。输入格式 Elmer `.sif` + ElmerGrid 网格。
- **两档网格**：coarse `0.254 mm`（25,558 单元）/ fine `0.127 mm`（100,100 单元），2 倍加密，gmsh 4.15.0 → ElmerGrid 26.2-main。
- **收敛容差**：三项关键量均 `10.0%`（`return_impedance_ohm_pct`、`peak_current_density_A_per_m2_pct`、
  `return_path_length_mm_pct`）；`origin=ENGINEERING_PRESET_BY_ASSISTANT_2026-12-23_PENDING_OWNER_SIGNOFF`、
  `owner_confirmed=false`。求解责任人须在开跑前明示确认，不得把它当成已批准的物理判据。
- **不改动 15:18 骨架**：`a3_b_skeleton.json` 保持 `filled_values=0`、SHA `9615a183…`，
  `mesh_inputs_manifest.json` / `stage_c_plan.json` / `p1_2_stage_gate.json` 的哈希绑定链不断裂。
  A3-4 作为独立证据锁定，未来由提交人统一回填骨架。

## 一键复放

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
D="runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif"
"$PY" -B "$D/stage_b_sif.py" --self-test   # 14/14 PASS，ElmerSolver 拒解 exit=1
"$PY" -B "$D/stage_b_sif.py"               # 重建 a3_4_lock.json 与两档 .sif
```

## 边界与阻断（未解除）

- A1 板厂能力原件 + attestation 仍缺（5 槽 `EMPTY_ORIGINAL`）；A3-1 激励、A3-2 端口、A3-3 边界仍 `null`；
  `stage_a` 未关闭、阶段 B `NOT_EXECUTED`、阶段 C `PLANNING_ONLY_NOT_EXECUTED`。
- 用户明示 GND 结构口径（L1/L2 双面 GND 铺铜 + 缝合过孔，不刻意连 GND 节点）仅作模型假设登记；
  不证明高频回流路径/阻抗/回路面积/EMC，也不豁免任何原件、实测或场求解门槛。
- 契约 `bb922d51…`、preflight `63707777…`、PCB `0343af42…`、16 项 `6/2/8`、生产 HOLD、
  不排名、分差 null、`--require-ready` 退出 2、`ABC_NOT_ADMITTED`（10 项阻断）均不变。
