# P1-2 按 A 走 · 演练用典型参数与 case.sif

**结论**：按用户 2026-12-24 16:16 明示「就按 A 走，先出演练用的典型参数和 case.sif」，本目录交付两样东西——**20 个 `<REQUIRED_*>` 占位符的通用典型参数映射**（`typical_parameters.json`）和**已真跑通过的两档 `case.sif`**（`work/coarse/case.sif`、`work/fine/case.sif`，逐字节相同，SHA `c974c51f…`）。两者都标 `ENGINEERING_ASSUMPTION_NOT_SOURCED` / `SYNTHETIC_NOT_PHYSICAL` / `NOT_EVIDENCE`，**不回填正式模板、不关任何判据、不解除生产 HOLD**。

正在使用 boardcraft-contest v1.0.0（底座 boardcraft v3.0.2）；适用 P1-2 开发线 A 路线离线演练。

> 说明：这两样在 14:55 那轮已落盘并两档真跑通过（coarse/fine 均 `exit=0`）。本轮补齐的是当时缺的一块——`assumed_inputs.json` 只有 7 项数值方法参数，没有覆盖正式模板 20 个占位符的典型值映射；现在把「典型参数」做实，并给出可复放的只读校验器。

---

## 1. 典型参数表（20 项，全部为假设值）

状态标记：`ASSUMPTION` = `ENGINEERING_ASSUMPTION_NOT_SOURCED`（行业常见量级中值/整数化取值，可一句话推翻）；`CLUE` = `TOPOLOGY_CLUE_NOT_SOURCED_EXCITATION`（已知拓扑线索，不是假设生成的值）。
消费程度：`direct` 演练直接消费 / `semantic_only` 语义对应但 Elmer 关键字不同 / `partial` 演练只覆盖一部分 / `not_consumed` 本次不参与求解。

| # | 占位符 | 组 | 典型值 | 单位 | 状态 | 消费 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `<REQUIRED_A1_MATERIAL_ID>` | A1 材料 | `1` | 材料编号 | ASSUMPTION | semantic_only |
| 2 | `<REQUIRED_A1_DK>` | A1 材料 | `4.3` | 无量纲 | ASSUMPTION | not_consumed |
| 3 | `<REQUIRED_A1_DF>` | A1 材料 | `0.02` | 无量纲 | ASSUMPTION | not_consumed |
| 4 | `<REQUIRED_A1_COPPER_CONDUCTIVITY>` | A1 材料 | `5.96e7` | S/m | ASSUMPTION | semantic_only |
| 5 | `<REQUIRED_A1_COPPER_THICKNESS>` | A1 材料 | `3.5e-5` | m（1 oz ≈ 35 µm） | ASSUMPTION | not_consumed |
| 6 | `<REQUIRED_A3_1_EXCITATION_V>` | A3-1 激励 | `3.3` | V | ASSUMPTION | not_consumed |
| 7 | `<REQUIRED_A3_1_FREQUENCY_HZ>` | A3-1 激励 | `1000.0` | Hz | ASSUMPTION | not_consumed |
| 8 | `<REQUIRED_A3_1_RISE_TIME_S>` | A3-1 激励 | `2e-9` | s | ASSUMPTION | not_consumed |
| 9 | `<REQUIRED_A3_1_TIMESTEPPING_METHOD>` | A3-1 激励 | `BDF` | 方法名 | ASSUMPTION | not_consumed |
| 10 | `<REQUIRED_A3_2_SOURCE_PAD>` | A3-2 端口 | `U2.30` | 焊盘编号 | **CLUE** | not_consumed |
| 11 | `<REQUIRED_A3_3_SIMULATION_TYPE>` | A3-3 边界 | `Steady` | 求解类型 | ASSUMPTION | direct |
| 12 | `<REQUIRED_A3_4_MAX_ITERATIONS>` | A3-4 判据 | `2` | 迭代次数 | ASSUMPTION | direct |
| 13 | `<REQUIRED_A3_4_POST_FILE>` | A3-4 判据 | `assumed_case.vtu` | 文件名 | ASSUMPTION | direct |
| 14 | `<REQUIRED_A3_3_ACTIVE_SOLVER_COUNT>` | A3-3 边界 | `1` | 个数 | ASSUMPTION | direct |
| 15 | `<REQUIRED_A3_3_EQUATION>` | A3-3 边界 | `Static Current` | 方程名 | ASSUMPTION | direct |
| 16 | `<REQUIRED_A3_3_SOLVER_MODULE>` | A3-3 边界 | `StatCurrentSolve` | 模块名 | ASSUMPTION | direct |
| 17 | `<REQUIRED_A3_3_SOLVER_ROUTINE>` | A3-3 边界 | `StatCurrentSolver` | 例程名 | ASSUMPTION | direct |
| 18 | `<REQUIRED_A3_3_SOURCE_BOUNDARY_ID>` | A3-3 边界 | `1` | 边界编号 | ASSUMPTION | partial |
| 19 | `<REQUIRED_A3_3_GROUND_BOUNDARY_ID>` | A3-3 边界 | `2` | 边界编号 | ASSUMPTION | not_consumed |
| 20 | `<REQUIRED_A3_3_GROUND_FLAG>` | A3-3 边界 | `Logical True` | 逻辑值 | ASSUMPTION | partial |

每项在 `typical_parameters.json` 里都带 `sif_keyword`（对应模板里的关键字）、`basis`（取值依据）、`drill_counterpart`（演练 `.sif` 里对应哪一行）、`unit_of_truth`（真正该由谁给）。**`U2.30` 单列 CLUE**：它来自已知拓扑 `U2.30(PA9) → R8.1 → 560Ω → B_LED → LED1.6`，只是网络连接，不构成 A3-2 端口激励定义。

**值的性质**：全部为行业常见量级的中值/整数化取值，不带 `attestation`、不带 `source_citation`、不带 `original_sha256`。FR-4 Dk 4.3 / Df 0.02、1 oz 铜 35 µm、3.3 V GPIO、1 kHz PWM、2 ns 快沿都是典型量级，**不是本板实测、不是板厂规范、不是固件配置**。

---

## 2. 演练用 `case.sif` 全文

`work/coarse/case.sif` 与 `work/fine/case.sif` 逐字节相同（差异只在两档网格目录 `elmer_view_L1`，由 `drill.py` 复制）。标准 Elmer 语法，非参数化模板：

```sif
! P1-2 ASSUMED-CONDITION DRILL ONLY - SYNTHETIC_NOT_PHYSICAL - NOT_EVIDENCE
! 参数是通用工程假设/数值方法参数，不是 A1 板厂原件或 A3 来源值。
! 只验证求解链/工具链/两档网格可用，不产出 BLUE 回流场量结论。
Check Keywords "Warn"
Header
  Mesh DB "." "elmer_view_L1"
  Results Directory "results"
End
Simulation
  Max Output Level = 5
  Coordinate System = Cartesian 2D
  Simulation Type = Steady
  Steady State Max Iterations = 2
  Output Intervals = 1
  Post File = "assumed_case.vtu"
End
Body 1
  Target Bodies(1) = 2
  Equation = 1
  Material = 1
  Body Force = 1
End
Body Force 1
  Current Source = Real 1000000.0
End
Equation 1
  Active Solvers(1) = 1
End
Solver 1
  Equation = Static Current
  Variable = Potential
  Variable DOFs = 1
  Procedure = "StatCurrentSolve" "StatCurrentSolver"
  Linear System Solver = Direct
  Linear System Direct Method = UMFPack
  Linear System Max Iterations = 500
  Linear System Convergence Tolerance = 1.0e-8
  Steady State Convergence Tolerance = 1.0e-4
End
Material 1
  Name = "ASSUMED_COPPER_SYNTHETIC"
  Electric Conductivity = Real 5.960e+07
End
Boundary Condition 1
  Target Boundaries(1) = 1
  Potential = Real 0.0
End
```

### 参数 → `.sif` 字段映射（唯一真源 `assumed_inputs.json`）

| `.sif` 行 | 来源键 | 值 |
| --- | --- | --- |
| `Simulation Type = Steady` | `drill_parameters.equation` 配套 | 稳态 |
| `Steady State Max Iterations = 2` | `steady_state_max_iterations` | `2` |
| `Post File = "assumed_case.vtu"` | `post_file` | `assumed_case.vtu` |
| `Current Source = Real 1000000.0` | `current_source_A_per_m3` | `1.0e6` A/m³ |
| `Equation = Static Current` | `equation` | `Static Current` |
| `Procedure = "StatCurrentSolve" "StatCurrentSolver"` | `solver_procedure` | 本地编译模块 |
| `Name = "ASSUMED_COPPER_SYNTHETIC"` | `material_name` | 假设铜 |
| `Electric Conductivity = Real 5.960e+07` | `electric_conductivity_S_per_m` | `5.96e7` S/m |
| `Potential = Real 0.0` | `boundary_potential_V` | `0.0` V |

生成逻辑只有一处：`drill.py::render_sif()` 读 `assumed_inputs.json` 渲染。`check_typical_parameters.py` 用 `importlib` 调它做比对，保证落盘的 `case.sif` 与参数表逐字节一致，不允许手改漂移。

---

## 3. 真跑结果（求解链观察，非物理量）

```bash
D="runs/P0-Pulse-R2-BLUE/20261224-1455-p1-2-assumed-condition-drill"
"D:/software/Programming/python.exe" -B "$D/drill.py"
```

| 档 | 网格 | exit | 结果文件 | 稳态收敛范数（日志） | 耗时 |
| --- | --- | --- | --- | --- | --- |
| coarse | 0.254 mm / 12,782 节点 | 0 | 2 | `0.22797574` | 0.43 s |
| fine | 0.127 mm / 50,053 节点 | 0 | 2 | `0.22905601` | 0.87 s |

求解器 `.toolchain/elmer/install/bin/ElmerSolver.exe`（SHA `5c482392…`，本地编译 `26.2-main Rev b9ae2cf`）。这证明**工具链 / 两档网格 / 求解器 / 输出链路可用**，不是 BLUE 回流阻抗、电流密度或回流路径长度，也不做两档收敛验收。

---

## 4. 为什么典型参数不能让正式模板可执行

这是本轮核实出来的**技术事实**，不是流程托辞：

1. **关键字不匹配**：正式模板的 `Voltage` / `Frequency` / `Rise Time` / `Relative Permittivity` / `Dielectric Loss Tangent` 属于高频/材料模型输入，`StatCurrentSolve` 不消费；`Check Keywords "Warn"` 只发警告，但方程与激励脱节，填了也算不出 BLUE 回流。
2. **边界编号冲突**：模板 `Boundary Condition 1` 和 `Boundary Condition 2` 都写 `Target Boundaries(1) = <占位符>`。源边界取 1、参考地边界取 2 只是假设；两个编号不能同值，必须由求解责任人依据 A2 的 200 mil 窗口与双面 GND 铺铜口径裁决。
3. **求解器结构由 A3-3 决定**：`Equation` / `Procedure` / `Active Solvers` 组合要依据 A1/A3 来源值确定，不能由执行方挑一个方便跑通的组合。

所以正式模板 `sif/{coarse,fine}/case.sif` 的 20 个占位符**一字不动**，演练另写标准 Elmer 语法 `case.sif`。`check_typical_parameters.py` 的 `formal_template_untouched` 与 `drill.py::check_formal_template_untouched` 双重守住这条。

---

## 5. 红线与边界

- 不得用典型参数替换正式模板占位符或回填 `sourced_inputs.json`；不得补 `signer`/`date`/`original_sha256` 或构造 attestation。
- 不得把典型值说成 A1/A3 来源值、设计复算结果或板厂能力规范；不得把两档结果说成场求解已执行或 BLUE 回流已证实/证伪。
- 不得调用 `validate_solve_result`、不写 `solve_result.json`、不改 `a3_b_skeleton.json`、不写总准入；不得据本表解除生产 HOLD、开启排名或推进 P1-3。
- **waive ≠ closed**：U2 仍 `blocked`、`inbox/U2/` 仍只有模板、16 项契约与 `preflight.json` 一字不动、`--require-ready` 退出 2、`ABC_NOT_ADMITTED` 10 项阻断不变。

## 6. 复放命令

```bash
PY="D:/software/Programming/python.exe"
D="runs/P0-Pulse-R2-BLUE/20261224-1455-p1-2-assumed-condition-drill"
"$PY" -B "$D/check_typical_parameters.py"              # 只读一致性校验，errors=0
"$PY" -B "$D/check_typical_parameters.py" --self-test  # 17/17 PASS
"$PY" -B "$D/drill.py" --self-test                     # 19/19 PASS
"$PY" -B "$D/drill.py"                                 # 真跑两档（隔离副本）
"$PY" -B "$D/drill.py" --verify-only                   # 只读复核已落盘报告
```

> 环境提示：`D:/software/Programming/python.exe` 的 shapely 兼容层目录 `E:/Temp/BoardCraftGeometry` 曾被系统清理，若 `replay_all` / `quality.py --check` 报 `No module named 'shapely'`，改用 `D:/software/FreeCAD 1.1/bin/python.exe`（自带 shapely 2.2.0）。

## 7. 下一步

典型参数与 `case.sif` 已就位，可接的是**两档收敛对照演练**（同一假设工况下比较 coarse/fine 的收敛范数与耗时、验证网格加密不炸），或转向不依赖外部原件的 A2 纯几何/拓扑回流路径可达性分析。两者都不解除 HOLD、不推进投板/排名线。
