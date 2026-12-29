# P1-2 阶段 B 离线前置：BLUE 近端两档网格输入与自检

**状态**：`INPUTS_AND_MESH_READY_NOT_FIELD_SOLVED`。本目录只完成几何→两档网格→Elmer 输入模板与格式/质量自检，**未执行场求解、无任何场量结果**。

## 输入与边界

| 项 | 值 |
|---|---|
| 几何来源 | A2 `stage_a_geometry.json`（SHA `5e36f70b…`），绑定 PCB `0343af42…` |
| 窗口 | BLUE 及过孔包围盒外扩 200 mil，范围 `[1000,1037,1770,1714] mil` |
| 几何内容 | 5 段 BLUE（10 mil 宽）、2 个 BLUE 换层过孔（24/12 mil）、3 个近端 GND 缝合过孔（最近 74 mil）；L1/L2 各一份 2D 视图 |
| GND 口径 | 用户明示「L1/L2 双面 GND 铺铜 + 缝合过孔」，不新增 BLUE 专用回流过孔；窗口域仅作几何计算窗口，**不是**实测 GND 铺铜多边形轮廓 |
| 禁止填充 | A1 层叠/Dk/Df/铜厚/阻焊、A3 激励/端口/边界数值全部 pending；`case_template.sif` 无 Equation/Solver/Material/BodyForce，实测 `ElmerSolver` 退出 1 且无结果文件（见 `sif_refusal_check.json`） |
| 网格尺寸 | 方法参数（非物理输入）：粗档 `0.254 mm` / 细档 `0.127 mm`，2 倍加密 |

## 实测产物

| 档位 | 网格尺寸 | 节点（L1+L2） | 单元（L1+L2） | Elmer 边界元 |
|---|---|---|---|---|
| coarse | 0.254 mm | 12,782 | 25,558 | 580 |
| fine | 0.127 mm | 50,053 | 100,100 | 1,160 |

两档均通过 `gmsh 4.15.0` 生成 `.msh` 并由 `ElmerGrid 26.2-main (Rev: b9ae2cf)` 转换为 Elmer 网格格式，节点数逐层一致、边界元非零；所有日志、`.geo`、`.msh`、Elmer 网格头与 SHA 见 `mesh_inputs_manifest.json`。

## 复放

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
F="runs/P0-Pulse-R2-BLUE/20261223-1625-p1-2-mesh-inputs/mesh_input_generator.py"
"$PY" -B "$F" --self-test   # 19/19 PASS（含隔离副本真实生成、负例拒绝、模板拒解实证）
"$PY" -B "$F"               # 重新生成两档网格与清单
```

依赖本机已装工具链（未装系统目录）：`D:/software/FreeCAD 1.1/bin/gmsh.exe`、`.toolchain/elmer/install/bin/ElmerGrid.exe`（与 `ElmerSolver.exe` 同目录）。

## 未来如何接阶段 B 门禁

A1 板厂能力原件 + attestation、A3 三项有来源数值到位后：
1. 锁定 A3-4 求解器版本、网格参数与三项关键量收敛容差；
2. 补齐 3D 层叠网格与 `.sif` 物理/边界段（本目录仅 2D 视图，不含 A1 厚度）；
3. 以两档原始数据、求解器日志、输入 SHA 调用 `runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/a3_b_skeleton.py::validate_solve_result` 验收；
4. 未跑出真实场量前，`field_solve_executed=false`、`proven_return_for_blue=false`，不得以本目录网格或 A2 几何缺口冒充回流结论。

## 未证明 / 不变

不证明场分布、回流阻抗、电流密度、回流路径或 EMC；不构成可投板、可排名或分差依据。契约 `bb922d51…`、preflight `63707777…`、PCB `0343af42…`、6/2/8、生产 HOLD、不排名、分差 null、`--require-ready` 退出 2 均不变。
