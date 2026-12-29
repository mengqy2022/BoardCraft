# P1-2 两档收敛对照演练 · 收敛范数与耗时比较

**结论**：按用户 2026-12-24 16:51 明示「先做两档收敛对照演练，比较收敛范数和耗时」，在假设工况下真调本地 ElmerSolver 对 coarse/fine 各跑 3 次，比较 NRM 序列与 CPU/REAL 耗时。两档均 `exit=0`、无 stderr、结果文件齐、NRM 有限且非增、RELC 归零，**网格加密不炸**；verdict `TWO_LEVEL_CONVERGENCE_DRILL_ONLY_NOT_EVIDENCE`，`--self-test` **27/27 PASS**。

> 口径：这里的「收敛范数」是 Elmer 日志 `ComputeChange: SS (ITER=...) (NRM,RELC)` 的**数值迭代范数**，不是 BLUE 回流阻抗/电流密度/回流路径长度；不是 A3-4 锁定的三项关键量 10% 收敛验收。结果标 `SYNTHETIC_NOT_PHYSICAL` / `NOT_EVIDENCE`。

## 交付文件

| 文件 | 内容 |
| --- | --- |
| `convergence_drill.py` | 只读绑定校验 + 隔离副本两档各 3 次真跑 + 序列/耗时解析 + 对照 + 红线校验 + 探针 |
| `convergence_comparison.json` | **主交付**：两档明细、对照指标、5 条禁止解释 |
| `verdict.json` | 完整报告（14 份 SHA 绑定、6 次运行原始观测、校验结果） |
| `convergence_probes.json` | 27/27 PASS |
| `work/coarse/`、`work/fine/` | 网格副本、`case.sif`、3 次 `run*_stdout.log` / `run*_stderr.log`、`results/` |

## 方法（数值方法参数，非 A1/A3 物理输入）

- 求解器 `.toolchain/elmer/install/bin/ElmerSolver.exe`（SHA `5c482392…`，本地编译 `26.2-main Rev b9ae2cf`）
- `Static Current` / `StatCurrentSolver` + UMFPack 直接解；两档网格来自 `20261223-1625-p1-2-mesh-inputs`
- `Steady State Max Iterations = 10`：先探测证明线性稳态问题在 ITER=2（RELC=0）后提前收敛，**增大迭代上限不产生更多收敛点**，故 NRM 序列只有 2 个点是真实行为，不是截断
- 每档重复 **3 次**取耗时中位数/min/max，避免单次计时噪声；耗时来自日志 `SOLVER TOTAL TIME(CPU,REAL)`，含进程启动与网格加载

## 两档对照

| 项 | coarse | fine |
| --- | --- | --- |
| 网格尺寸 | 0.254 mm | 0.127 mm |
| 节点（`elmer_view_L1`） | 6,383 | 25,015 |
| 单元 / 边界单元 | 12,315 / 290 | 49,188 / 580 |
| NRM 序列 | `[0.22797574, 0.22797574]` | `[0.22905601, 0.22905601]` |
| RELC 序列 | `[2.0, 0.0]` | `[2.0, 0.0]` |
| 迭代点 | ITER 1, 2 | ITER 1, 2 |
| CPU 3 次（s） | 0.40 / 0.43 / 0.38 | 0.91 / 0.92 / 0.88 |
| CPU 中位数（s） | **0.40** | **0.91** |
| CPU/千节点（s） | 0.0627 | 0.0364 |
| exit / 结果文件 / stderr | 0 / 2×25 B / 空 | 0 / 2×25 B / 空 |

**两档比值**：NRM 相对差 **0.4739%**、CPU 比 **2.275×**、节点比 **3.919×**、单元比 3.994×、网格尺寸加密比 2.0×；`healthy_refinement=true`。

## 三个可判定观察

1. **两档都是一次直接解即收敛**：NRM 在 ITER=1 后恒定（非增、有限、3 次重复完全一致），RELC 从 2.0 降到 0.0 后 Elmer 提前退出。不存在迭代衰减曲线，也没有发散/NaN/Inf。
2. **加密不炸**：节点从 6,383 增至 25,015（3.92×），CPU 仅从 0.40 s 增至 0.91 s（2.28×），远低于节点比；每千节点耗时反而从 0.0627 s 降到 0.0364 s，说明固定开销（进程启动、网格加载、初始化）在 coarse 上占比更大。**这是本机该规模区间的观察，不是可移植性能基准或成本外推。**
3. **解对网格的敏感性很小**：NRM 相对差 0.4739%。但这是稳态电流数值范数之差，**不等于** A3-4 要求的 `return_impedance_ohm_pct` / `peak_current_density_A_per_m2_pct` / `return_path_length_mm_pct` 三项 10% 收敛验收（那需要真 BLUE 场求解与来源值），不得据此宣称两档网格收敛通过。

结果文件为 **25 B 二进制 VTU 占位**，只证明输出链路可用，不含可解读场量数据。

## 红线与边界

- 正式 `.sif` 模板（coarse/fine）与 20 个 `<REQUIRED_*>` 占位符**逐字节未动**；演练另写 `work/*/case.sif`（含 `SYNTHETIC_NOT_PHYSICAL` / `NOT_EVIDENCE` 头标记）。
- `a3_4_convergence_acceptance_performed=false`、`validate_solve_result_called=false`；不写 `solve_result.json`、不写回 `a3_b_skeleton.json`、不改总准入/`p1_readiness`/契约/preflight/PCB/归档/cam.json；不代签、不构造 attestation。
- 14 份绑定文件 SHA 实测一致（solver、两档 `mesh.header`、网格清单、A3-4 锁、两档模板、上轮 `assumed_inputs.json` 与 `verdict.json`、总准入、骨架、readiness、契约、preflight）；未改上轮 `20261224-1455` 目录任何文件。
- **waive ≠ closed**：U2 仍 `blocked`、`inbox/U2/` 仍只有模板；生产 HOLD、不排名、分差 null、`ABC_NOT_ADMITTED` 10 项阻断、`--require-ready` 退出 2 全部不变。

## 复放

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
D="runs/P0-Pulse-R2-BLUE/20261224-1655-p1-2-two-level-convergence-drill"
"$PY" -B "$D/convergence_drill.py"               # 两档各 3 次真跑（隔离副本）
"$PY" -B "$D/convergence_drill.py" --self-test   # 27/27
"$PY" -B "$D/convergence_drill.py" --verify-only # 只读复核已落盘报告
```

> 环境提示：`D:/software/Programming/python.exe` 的 shapely 兼容层目录 `E:/Temp/BoardCraftGeometry` 曾被系统清理；跑全链 `replay_all` / `quality.py --check` 请用 FreeCAD Python（自带 shapely 2.2.0）。

## 下一步

开发线仍可做不依赖外部原件的内容：A2 纯几何/拓扑回流路径可达性分析、归档复核、门禁反例、文档提交推送。撤销 waive 并补齐全部责任方原件后，才按 SOP 恢复投板/排名线。
