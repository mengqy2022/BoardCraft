# P1-2 阶段 A/B/C 总准入检查

**当前判定**：`ABC_NOT_ADMITTED`（`stage_abc_admitted=false`、`can_enter_p1_3=false`、阻断 10 项、绑定链与生产 HOLD 完整）。

本脚本是**只读编排器**：把三阶段已有验收器串成一条准入链，不重写、不复制、不放宽任何底层判据。

## 复放

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
G="runs/P0-Pulse-R2-BLUE/20261223-1647-p1-2-stage-gate"
"$PY" -B "$G/p1_2_stage_gate.py"              # 生成 p1_2_stage_gate.json
"$PY" -B "$G/p1_2_stage_gate.py" --self-test   # 17/17 探针，隔离临时目录
```

## 串联的底层验收器

| 段 | 直接调用的底层入口 | 当前状态 |
|---|---|---|
| 全链绑定 | 核对 PCB `0343af42…` → A2 `5e36f70b…` → A2 verdict → B skeleton → mesh manifest → C plan 的 SHA 链 | `ok=true` |
| 阶段 A | `verdict.json`（A1/A2/A3 状态、`stage_a_closed`）+ `negative_probes.json` 6/6 | `ok=false`（A1 原件、A3 数值缺） |
| 阶段 B | `mesh_input_generator.validate_inputs` + `a3_b_skeleton.validate_solve_result`（逐条结果） | `ok=false`（两档网格输入就绪，求解 `NOT_EXECUTED`） |
| 阶段 C | `stage_c_plan.validate_inputs` + `validate_stage_c_result`（逐份成果包） | `ok=false`（仅计划框架，无 DFM/实测/EMC-热成果） |
| 生产 HOLD | 契约 `bb922d51…`、preflight `63707777…`、`production_release/hardware_tested=false`、`effective_uf` 全 null | `ok=true` |

## 当前 10 项阻断

- A：`a_stage_closed`、`a1_materials_attested`、`a3_sourced_values_filled`
- B：`b_converged_solve_present`、`b_validate_solve_result_called`
- C：`c_plan_closed`、`c1_dfm_and_common_conditions`、`c2_all_measurement_points_recorded`、`c3_prerequisites_frozen`、`c_validate_result_called`

## 探针（17/17）

1. 当前状态：三阶段各自未准入、绑定链一致、生产 HOLD 完整、四个底层验收器可导入。
2. 直接底层检出：B 单档网格被拒、B 在 A1/A3 未关闭时被拒、C 完整隔离成果放行、C 缺 attestation 被拒、C 以场求解冒充实测被拒。
3. 隔离副本整链负例：篡改 PCB、篡改 A2 几何（底层 B/C 输入契约真实拒绝）、伪造 `stage_a_closed=true` 但 A1/A3 仍空、伪造 B 结果、伪造 C 成果包、翻转 `production_release=true`、篡改契约字节。

合成文件只在系统临时目录，真实证据、契约、`preflight.json`、PCB 与三阶段落盘结果全程只读。

## 边界

`stage_abc_admitted=true` **仅表示** P1-2 阶段 A/B/C 三阶段自身齐备，**不等于 P1-3 可进**：另需 16 项契约全 closed、`--r2 --require-ready` 退出 0、共同制造条件双方确认、材料授权与 `SOURCES.md` 澄清、`ranking_blockers` 清零、B 组对照实验由用户明示 waive。本检查不证明 BLUE 回流结论、可投板、分差或排名。
