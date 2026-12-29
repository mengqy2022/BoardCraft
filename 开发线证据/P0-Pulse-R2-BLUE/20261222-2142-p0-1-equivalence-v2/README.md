# P0-1 · 补 equivalence-v2.json（数值规范化全字段等价性签名）

**结论：P0-1 完成。** 追加 `20261222-2046-v07-v09/evidence/equivalence-v2.json`，用全字段数值规范化签名证明候选 26 与当前 EDA 等价态几何一致，并附 8 行差异归因表与 7 个反例/对照探针（4 拒 3 放全部按预期）。`check_pcb_stage.py --stage final` 复验仍 OK。

用户指令「先做 P0-1，把 equivalence-v2.json 补上」。本轮只追加新证据与脚本，**未改** `equivalence.json`、`PCB_STAGE_FINAL.json`、任何 PCB、工具源码、全局 Skill 与安全策略；未调用 EDA 写操作。

## 为什么需要 v2

`equivalence.json` 的 7 类签名中 `POUR`/`POURED` 只取 `netName`/`layerId`、`TEARDROP` 不含 `path`、`COMPONENT` 不含位号，且 `measure`/`copper_review` 复算报告不覆盖 pourFill 轮廓。因此"same geometry"结论虽成立，但论证不足：铺铜轮廓被改写而网名/层不变时仍会判等价，把 20:20 A/B 终检的 CLI live 证据错用到候选 26 上。

## 签名口径（`build_equivalence_v2.py`）

- 独立解析 epcb2 行 `<header>||<attrs>|`，按记录构造 canonical = `[type, header(除 ticket), attrs(全字段)]`，排序后逐类 SHA-256；overall = SHA-256 of `(type, signature)` 对。
- **覆盖**：`LINE/VIA/TEARDROP/POUR/POURED/COMPONENT/PAD_NET/DOCHEAD` 八类共 529 条记录；`path`、`pourFill` 数值轮廓、`refs`、`attrs`、`footprintPrimitives`、`padNet`、角度/线宽/层全部计入。
- **排除**（仅为保存/重铺再生的噪声）：header `ticket`；`DOCHEAD.client/updateTime/version`；`pourFill[].id`。
- **数值规范化**：浮点统一 `.15g`，消除 `12.400000000000006` 一类文本表示差异。
- 两份 PCB 全字段签名完全一致：`d0c95b3ce68cc4a42335aa8f6af0ce975808dea5619181c54d2558eee4ccf3bd`。

## 8 行差异归因表（`diff_attribution`）

| 类型 | 条数 | 差异字段 | 分类 |
|---|---|---|---|
| TEARDROP | 5 | `ticket` 9017–9021 → 2559–2563 | metadata_regeneration |
| DOCHEAD | 1 | `client` ca741d71…→7b3cbd04…、`updateTime`/`version` 1797902759258→1797942208944 | metadata_regeneration |
| POURED | 2 | `pourFill[].id` 重新生成 | metadata_regeneration |

`pourfill_numeric_contours` 复核：两个 POURED 的数值序列分别 2748 / 605 个数，`max_abs_diff=0.0`、`sequence_equal=true`。因此 v2 的 `corrigendum` 明确更正 `equivalence.json` 里 "byte difference is save/repour metadata" 的不精确措辞——差异是**元数据 + pourFill 段 id 重生成**，不是铺铜几何变化。

## 反例与对照探针（`negative_probes.json`）

在临时副本上改字节，重算 overall 签名；基线 `d0c95b3c…`：

| 用例 | 类别 | 期望 | 结果 |
|---|---|---|---|
| `pourfill_value`（pourFill 坐标 +0.5） | geometry | reject | 签名变化 ✅ |
| `teardrop_path`（泪滴 path +0.5） | geometry | reject | 签名变化 ✅ |
| `line_start`（LINE.startX +1） | geometry | reject | 签名变化 ✅ |
| `component_x`（COMPONENT.x +1） | geometry | reject | 签名变化 ✅ |
| `ticket_only` | metadata | allow | 签名不变 ✅ |
| `dochead_only` | metadata | allow | 签名不变 ✅ |
| `pourfill_id_only` | metadata | allow | 签名不变 ✅ |

7/7 通过：既能抓到几何改动，也不被保存元数据噪声误伤。**这正是旧签名缺的能力。**

## 与现有证据链的关系

v2 的 `inputs` 记录四份输入的实测 SHA：候选 26 源 `0343af42…`、当前 EDA 等价态 `241079ca…`、`equivalence.json` `1e3d88e4…`、`PCB_STAGE_FINAL.json` `9b7cc0eb…`，可双向核对。`supersedes_nothing` 明确 `equivalence.json` 作为历史证据保留、不重写。

**未登记进 `PCB_STAGE_FINAL.json` 的 artifacts**（该文件是已通过门禁的记录，本轮不改动）；登记动作与规则路由一起放在 P0-3。v2 目前由 `build_equivalence_v2.py` 可复现、`negative_probes.json` 可重放、以及四处交接文档引用共同约束。

## 边界与复现

- 边界不变：生产 HOLD、不排名、分差 null；`pulse_preflight --r2 --require-ready` 仍返回 2；组织意义上的独立复核仍缺位；BLUE 近端回流场求解、实测/认证/DFM、共同制造条件、材料归属授权与 `SOURCES.md` 澄清待处理。
- 签名规范化用 `.15g`，低于该精度的差异不宣称可检出；不运行 EDA、不证明制造/铺铜覆盖/硬件性能。
- 复现：`cd runs/P0-Pulse-R2-BLUE/20261222-2142-p0-1-equivalence-v2 && python -B build_equivalence_v2.py --force`（幂等，`--force` 覆盖 v2 与探针结果，仅刷新 UTC 与实测 SHA）。
- 下一步：**P0-2** 新增 `tools/check_v09_review.py` + 反例探针，把 V09 六类变成一键可复放门禁；**P0-3** 把 v2 与 V09 门禁注册进规则路由/规则门禁（含把 v2 登记进 artifacts）。
