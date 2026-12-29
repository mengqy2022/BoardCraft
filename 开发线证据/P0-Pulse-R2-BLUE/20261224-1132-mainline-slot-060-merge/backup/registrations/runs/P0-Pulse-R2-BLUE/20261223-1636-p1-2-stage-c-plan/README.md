# P1-2 阶段 C：实测 / DFM 计划框架（开发线，纯离线）

**状态**：`PLANNING_ONLY_NOT_EXECUTED`；`measured_values_filled=0`；`dfm_report_present=false`；`prototype_measurement_present=false`；`emc_thermal_executed=false`。

本目录只定义**条目、测量点锚点、责任方作业单模板与未来成果验收契约**，不产出 DFM 报告、实测波形、EMC/热结论，不替代 `inbox/U1|U2|3|4|5` 责任方原件与 `attestation`，不改写契约、`preflight.json` 或 PCB。

## 复放

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
D="runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan"
"$PY" -B "$D/stage_c_plan.py"          # 生成 stage_c_plan.json 与三份空作业单模板
"$PY" -B "$D/stage_c_plan.py" --self-test   # 28/28 正/负例探针，隔离临时目录
```

## 输入绑定

| 输入 | SHA-256 |
|---|---|
| PCB `PCB1.epcb2` | `0343af426f904608dfe89237bf2e5e55cf64f45fbb28be10b7ca43bf26b0cf26` |
| A2 `stage_a_geometry.json` | `5e36f70bc666de8ed3e1ccfe5adc89310d4c20c9bc7d54ad3323dc0d770b90d9` |

另绑定 A2 verdict、`a3_b_skeleton.json`、`mesh_inputs_manifest.json`、`PLAN.md`、`preflight.json`、`preflight_closure.json`、两批 inputs manifest，逐份 SHA 记于 `stage_c_plan.json` 的 `input_bindings.files_sha256`。任一漂移即拒绝构建。

## 三类条目

| ID | 责任方 | 内容 | 交叉 |
|---|---|---|---|
| `C1_fab_assembly_dfm` | 板厂 + 贴片/钢网厂 | 能力版本、DFM 报告、钢网开口图、1:1 贴装图与首件极性；共同制造条件双方确认 | preflight 输入②③、`inbox/U2|3|4`、阶段 A1（共用同一份板厂能力版本） |
| `C2_prototype_measurement` | 样机实测 | BLUE 时域波形、换层过孔近场、参考铜缺口近场、3V3 对照 | `inbox/5`（L3/C1c/C1d）、`inbox/4`（U3/U4b/S2），不得重复计数或互相替代 |
| `C3_emc_thermal` | EMC / 热 | 认证范围与热实测计划 | `execution_allowed=false`，须 A1/A3/B/C1/C2 五项前置全冻结后才允许执行 |

## 六个 BLUE 测量点（锚定 A2 实测坐标）

| 点 | 锚点 | 测量量 | 备注 |
|---|---|---|---|
| MP-01 | `(1200, 1237)` L1 段起点 | U2.30 源端波形：上升沿/过冲/振铃 | 高阻低电容探头 + 地弹簧 |
| MP-02 | `(1570, 1514)` L1 段终点 | R8.1 负载端波形与 MP-01 配对 | 双探头等长、通道延迟校准 |
| MP-03 | 换层过孔 `(1254, 1414)` | 近端 H 场扫掠，最近 GND 缝合孔 `(1126, 1340)` / 74 mil | 不剖板、不割铜 |
| MP-04 | 换层过孔 `(1520, 1514)` | 第二换层处近场扫掠 | 与 MP-03 同探头高度/步进 |
| MP-05 | 对面参考铜最低覆盖段 `covered_ratio=0.192049` | 参考铜缺口附近场强热点 | 与 MP-03/04 同设置对照 |
| MP-06 | 控制变量 | 3V3 电源轨纹波 | 排除电源耦合误判 |

**采样率、带宽、触发与激励条件全部 `null`**：A3 激励/端口/边界 `filled_values=0`，不预设频率或上升沿，待有来源数值冻结后填写。

## GND 结构口径（用户明示 2026-12-23 15:18）

L1/L2 双面 GND 铺铜 + 缝合过孔，节点连线阶段不刻意逐信号连 GND。该口径只作模型假设（`usable_as_model_assumption=true`），**不作激励**（`usable_as_excitation=false`）；实测仍须检验实际回流与近场，不得因无 BLUE 专用回流过孔预判失效，也不得以结构口径豁免实测。

## 未来成果怎么过门禁

`stage_c_plan.py` 暴露 `validate_stage_c_result(result, plan, root)`，要求成果包同时满足：

- `schema=p1-2-stage-c-result-v1`、`pcb_sha256` 与 `plan_sha256` 绑定当前版本；
- 签署 `attestation` 四字段（`original_file` / `signer` / `date` / `original_sha256`）非占位符，原件 SHA 与声明一致；
- `raw_data_files` 非空且逐项 SHA 一致（截图不能替代），`instrument_settings.model` 非空；
- `source_of_truth` 不得为场求解、设计复算、数据手册插算、估算、OCR 或公开器件页；
- `no_simulation_as_measurement=true`；
- C3 须五项前置 `prerequisites_frozen` 全为 `true`。

`requests/` 下三份 `.md` 均标注 `TEMPLATE_NOT_ORIGINAL_NOT_ATTESTATION`，**不是**原件或签署 attestation，且校验器显式拒绝把模板当原件。

## 边界

不证明 BLUE 回流路径已证实/证伪、可制造性批准、样机或 EMC/热实测结论；16 项契约仍 6/2/8、5 槽空、生产 HOLD、不排名、分差 null、`--require-ready` 退出 2；阶段 A/B/C 未全部关闭前不进 P1-3。
