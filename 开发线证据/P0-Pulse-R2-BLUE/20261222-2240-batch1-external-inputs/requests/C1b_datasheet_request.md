# ⑥ 器件厂家 / 采购资料请求 · C1b（并为 C1c 提供可追溯插算基础）

**项目**：BoardCraft F_Pulse_R2；BOM 精确料号 `CL21A475KAQNNNE`（C1, 4.7 µF）、`CL21A106KAYNNNE`（C3, 10 µF）
**请求目标**：关闭验收判据 `C1b`（`datasheet`）；`C1c` 仍需实测或可追溯插算 + 误差 + attestation
**请求日期**：2026-12-22

## 本轮已取得（官方公开检索，新独立来源）

Samsung Electro-Mechanics 官方 weblib 规格书页内嵌 `datasheetData` 逐点图表数据：

| 料号族 | 精确料号 | DCBias 点数 | x 范围 | 自身轨偏压 | 插算 DeltaC(%) |
| --- | --- | --- | --- | --- | --- |
| CL21A475KAQNNN | CL21A475KAQNNNE | 111 | 0–25 V | 5.25 V | 约 -33.96 |
| CL21A106KAYNNN | CL21A106KAYNNNE | 121 | 0–25 V | 3.37 V | 约 -31.40 |

同时取得 TCC、ACVolt、RippleCurr、|Z|_R 逐点系列；测量条件由页内字段给出（`dsDcFre=1000`、`dsDcSign=1.0`、`degC=25`、`tccType=X5R`），即 1 kHz / 1 Vrms / 25 °C 的 DeltaC(%)。源页面 HTML 与抽取结果已留 SHA-256（`c1b_official_curves.json`）。

## 仍缺（故本轮不擅自把 C1b 置 closed）

1. **老化（aging）逐点系列**或厂家关于 X5R 老化率/时间基线的书面声明；页内无独立 aging 曲线。
2. **精确封装码归属**：官方图表以族名（如 `CL21A106KAYNNN`）给出，页面列出 `...E` 等封装代码；需确认族级数据适用于 BOM 的精确封装码 `...E`。
3. 若走 PDF 路径：官方 PDF 原件 + 页码 + SHA-256（第三方托管的 Samsung 规格书 PDF 中 DC Bias 为 "Sample: X5R 10uF, 6.3V" 示例曲线，**不是**本 BOM 料号数据，不能用于插算 5.25 V / 3.37 V）。
4. 官方页标注"典型数据仅供设计参考、可变更、有疑问联系销售或 AE"，需明确典型数据可否作为设计验收依据。

## 边界（门禁铁律）

- 本批数据可用于 C1b 的厂家逐点曲线证据与 C1c 的**可追溯插算基础**；**不得**直接填入 `preflight.json` 的 `effective_uf`，也不得据此声称 `C1c` 已实测。
- `C1c` 属 `measurement` 高信任类，关闭需 5.25 V / 3.37 V 偏压 + 温度 + 老化组合下的有效容量（≥1 µF）或由本曲线可追溯插算并注明误差，且带签署 attestation。
- `C1d`（启动与负载阶跃）、`L3`（三色电流）仍属样机实测，与本批数据无关。

## 关闭口径（待用户当次决策）

- 严格口径：C1b 维持 `partial`，`remaining` 收窄为"缺老化逐点系列与精确封装码归属确认"，并把本批官方逐点数据追加为 evidence。
- 或用户明示接受"族级官方逐点数据 + 老化项登记为 open caveat"即满足 C1b 验收，再用 `apply_batch1.py --apply --accept-c1b` 置 closed（datasheet 类不需 attestation）。
