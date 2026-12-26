# 通用板厂工艺能力 DFM 规则预检

用户明确口径：**绘图 PCB 的软件不添加投板前实物测试功能**；软件侧直接采用「规则通过即通过」判定，优化为可配置的板厂工艺规则检查。
本目录是 MVP 落盘，复用已归档的嘉立创官方工艺能力页快照与 `contest_pins` / `pulse_geometry` 解析层，不重写既有工具。

## 文件

| 文件 | 作用 |
| --- | --- |
| `fab_capability_rules.json` | 可消费规则表：12 条规则，每条带 `selector`、`operator`、`threshold_mm`、官方原文 `quote` 与 `anchor`；含来源快照 URL/SHA/无版本号披露、单位口径、层数铜厚上下文 |
| `dfm_rules_check.py` | 只读预检器：从规则表读阈值（脚本不硬编码阈值）、从冻结 `PCB1.epcb2` 实算、逐条核对官方 HTML 原文锚点、判定并输出 JSON/MD/verdict；支持 `--self-test` / `--verify-only` |
| `dfm_rules_check.json` / `DFM_RULES_CHECK.md` / `verdict.json` | 实测结果与报告 |
| `dfm_probes.json` | 自检探针 22/22（12 正例 + 10 负例，负例在内存副本篡改，不落盘不改真源） |

## 复放

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
D="D:/workplace/workplace_Embedded/runs/P0-Pulse-R2-BLUE/20261226-1010-fab-capability-dfm-rules"
"$PY" -B "$D/dfm_rules_check.py"
"$PY" -B "$D/dfm_rules_check.py" --self-test
"$PY" -B "$D/dfm_rules_check.py" --verify-only
```

## 实测结果（2 层板 / 1 oz 口径）

12 条规则：**PASS 10 / FAIL 0 / NOT_APPLICABLE 1 / MANUAL_REVIEW 1**。

- 槽孔（DFM-S01~S04）：4 个 USB1 PTH 槽 `0.599999 × 1.20 mm`、长宽比 `2.000004`，过最小槽宽 0.5、最小槽长 1.0、长宽比 ≥2.0；无铜槽 0 个 → `NOT_APPLICABLE`。
- 过孔（DFM-V01~V03）：48 个 `0.3048 / 0.6096 mm`，焊环 `0.3048 mm`，全过。
- 走线（DFM-L01~L02）：199 条最细 `0.254 mm`；13283 对同层异网线最小边缘距 `0.2286 mm`，全过。
- 钻孔（DFM-H01）：52 个孔（48 过孔 + 4 NPTH `3.20 mm`）落在 `0.15~6.3 mm`。
- 板边（DFM-K01）：342 个铜对象距板框最近 `0.6096 mm ≥ 0.2 mm`。
- 丝印（DFM-T01）：`STRING.fontSize` 最小 `34 mil = 0.8636 mm < 1.0 mm`，但字号不等于实际字符高度，故判 `MANUAL_REVIEW`，不自动 PASS 也不硬判 FAIL。

## 如何接到软件里

1. 换板厂/层数/铜厚：只改 `fab_capability_rules.json` 的 `source`、`fabrication_context` 与 `rules[].threshold_mm` / `quote` / `anchor`，`dfm_rules_check.py` 无需改代码。
2. 换 PCB 输入：改 `BINDINGS["a2_pcb"]` 或由调用方传入 `load_scene(path)`；规则表与场景分离。
3. 接入软件的 DFM 面板：消费 `dfm_rules_check.json` 的 `results[]`（含 `status`、`measurement`、`worst_instance`、`quote`），把 `MANUAL_REVIEW` 单独列入人工复核清单。

## 口径与边界

- 判定 `DFM_FAB_CAPABILITY_RULES_PASS`：规则通过口径为 **0 FAIL**（10 PASS / 1 NOT_APPLICABLE / 1 MANUAL_REVIEW 待按导出字形人工复核）；`MANUAL_REVIEW` 不自动转 PASS。
- 软件侧不含投板前实物测试，不写回 PCB、不重铺铜、不跑 EDA/DRC/DFM 软件、不证明回流或电气连接、不调 `validate_solve_result`、不写 `solve_result.json`。
- 项目投板放行契约另行管理，不由本规则表代签或降级：公开工艺页无版本号、非针对本设计的书面确认，不替代 U2 或任何 preflight 判据；U2 `blocked`、生产 HOLD、10 项阻断、`--require-ready` 退出 2 均不变。

## 排障留痕

- 初版禁止措辞扫描命中边界声明中的「不替代 U2」，改为扫描判定正文并排除 `interpretation_limits` 否定声明，负例同步改篡改 `results[0].label`。
- 场景含 Shapely 几何对象，负例副本改用 `copy.deepcopy` 而非 JSON 序列化。
- `23.622 mil × 0.0254 = 0.599999 mm`（mil 量化误差），探针容差设 `1e-4 mm`。
