# 开发线通用参数化 `.sif` 渲染与两档真跑

**时点**：2026-12-24 23:35（GMT+8）
**决策依据**：用户 2026-12-24 23:35 明示「跳过需要现实板厂提供的内容，继续开发可以开发的内容！或者使用通用的参数，继续开发。我无法获得板厂的信息！」——与 `WAIVED_BY_USER` 一致：开发线用通用参数继续，不代签、不冒充责任方原件、不放宽投板/排名线门禁。
**判定**：`DEV_PARAMETERIZED_SIF_ONLY_NOT_EVIDENCE`；探针 **14/14 PASS**；`SYNTHETIC_NOT_PHYSICAL` / `NOT_EVIDENCE`。

## 1. 相对既有哪些实质增量

`20261224-1455-p1-2-assumed-condition-drill` 已用 8 项数值方法参数渲染 `assumed_case.sif` 跑通两档，`typical_parameters.json` 的 20 项里仅 9 项直接消费。本轮把通用参数链再推进一步：

| 增量 | 说明 |
| --- | --- |
| 按真实 Elmer body 分区 | `mesh.header` 实体表码 `202`/`303`（百位为 body 号）表明网格只有 **2 个 Elmer body**：`2=WINDOW_VIEW_L1` 窗口介质、`3=BLUE/GND 铜结构合并体`。`mesh.names` 的 7 个 BLUE + 6 个 GND 是 Gmsh 物理组，在 Elmer 网格中合并，如实登记不假拆 |
| 双材料入 SIF | `Material 1` 铜（导电率 `5.960e+07`、铜厚 `3.500e-05`）、`Material 2` 窗口介质（Dk `4.3`、Df `0.02`、数值正则化电导率 `1.0e-12`）；**Dk / Df / 铜厚三项此前仅登记，现真正进入 Material 段并被 Elmer 解析** |
| 20 项逐项消费核对 | **13/20 `sif_keyword`**、**7/20 `sif_comment_only`**；7 项受 `StatCurrentSolve`/`Steady` 模型限制仅注释登记（`V=3.3`、`f=1 kHz`、`rise=2 ns`、`BDF`、`U2.30`、源/地边界编号），不编造消费。详见 `dev_sif_parameter_map.json` |

## 2. 两档真跑实测

| 档 | 网格 | 结果 | NRM 末值 | RELC | CPU | 输出 |
| --- | --- | --- | --- | --- | --- | --- |
| coarse | 0.254 mm / 6,383 节点 / 12,315 单元 | exit 0 | `1.4798958e+11` | 2.0→0.0 | 0.36 s | 2× `.vtu` |
| fine | 0.127 mm / 25,015 节点 / 49,188 单元 | exit 0 | `1.4652613e+11` | 2.0→0.0 | 0.83 s | 2× `.vtu` |

两档 NRM 末值相对差 **0.9889%**。`NRM` 量级大是窗口介质 `1.0e-12 S/m` 下的电位场尺度，**不是 BLUE 回流阻抗/电流密度/回流路径长度**，也不等于 A3-4 三项关键量 10% 收敛验收。

**排障留痕（如实记录）**：初版误把 `mesh.names` 的 Gmsh 物理组 `3..15` 当作 Elmer body 逐块绑定，产生空 body，fine 网格 `Norm: NaN` 退出 1（降低电流源至 1e3 与提高介质电导率至 1e3 均无效）；按 `mesh.header` 修正为 `[2,3]` 后两档稳定退出 0。该失败与修复已写入 `dev_sif_comparison.json.numerical_regularization_note`。

## 3. 红线与状态不变

- 唯一参数真源：`typical_parameters.json`（20 项通用假设）+ `assumed_inputs.json`（数值方法参数）；15 份绑定 SHA 全一致。
- 正式 `.sif` 模板 20 个 `<REQUIRED_*>` 占位符逐字节未动；不回填 `sourced_inputs.json` / `stage_a_inputs.json`；不调 `validate_solve_result`、不写 `solve_result.json`；不改骨架/门禁/契约/`preflight.json`/PCB/归档。
- 不代签、不构造 attestation、不把通用参数说成 A1 板厂原件或 A3 来源值；U2 仍 `blocked`、`--require-ready` 退出 2、生产 HOLD、不排名、分差 null、`ABC_NOT_ADMITTED` 10 项阻断不变、未提交未推送。

## 4. 复放命令

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
D="runs/P0-Pulse-R2-BLUE/20261224-2340-p1-2-dev-parameterized-sif"
"$PY" -B "$D/dev_sif_renderer.py"           # 渲染 + 两档真跑 + 14 探针 + 写报告
"$PY" -B "$D/dev_sif_renderer.py" --self-test
```
