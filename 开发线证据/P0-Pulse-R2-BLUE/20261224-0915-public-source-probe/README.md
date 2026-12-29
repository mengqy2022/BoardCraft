# U1 / U2 公开原件可得性核查（2026-12-24 09:15）

**结论先行**：按用户提示，已从 **HRO 韩荣官网** 取得 TYPE-C-31-M-17 厂家原版产品图纸 PDF（含尺寸箭头、REV A、DRAWN 日期 2015.5.13），并从 **嘉立创官网** 取得工艺参数表与技术指导离线快照。但这些公开资料**不满足当前 `preflight_closure.json` 高信任类 `supplier_confirmation` 的关闭条件**，且嘉立创公开参数暴露出一项**实质性 DFM 冲突**。因此本目录只作公开资料核查留证，**未写入任何 `inbox/` 槽、未构造 `attestation.json`、未回填契约、未推进阶段 A**。

## 1. 已取得的真实公开原件（未入槽）

| 文件 | 来源 | SHA-256 | 性质 |
|---|---|---|---|
| `HRO_TYPE-C-3-1-M-17_hroparts.pdf` | `http://www.hroparts.com/item/filedown.asp?Ext=pdf&fname=3&id=4928` | `a0596b55eb62ae0ae0d24c077d11e7e51a4a60b6e20179eb5e8fd59eafbd4a8d` | HRO 原版产品图纸，1 页，190779 B；标题栏 `HRO 韩荣 ELECTRONICS CO., LTD` / `DETECTOR SWITCHS` / `PART NO. TYPE-C-31-M-17` / `DRAWN JKUN.LU 2015.5.13` / `REV. A` / `UNIT mm SCALE 1:1 SHEET 1 OF 1`；含尺寸箭头 |
| `JLC_vtechnology_20261224.html` | `https://www.jlc.com/portal/vtechnology.html` | `ec737686c836c5583980093e554280075a124b947d395ac71927c52fac06b9d3` | 嘉立创 PCB/FPC/SMT 工艺加工能力总览页快照，203434 B；全文无「版本号」字样 |
| `JLC_server_guide_4110_20261224.html` | `http://jlc-pcb.com/portal/server_guide_4110.html` | `b8bcdeacf22c61523e8b9ee99fe018f2e3004a6929fdc8b8743a80aaac106c7b` | 嘉立创《技术指导：下单前技术员必看》快照 |

派生检查图：`hro_rotated.png`、`hro_center_zoom.png`、`hro_dim_260_zoom.png`、`hro_pcb_edge_zoom.png`、`hro_title_zoom.png`、`hro_pages/page-0001.png`（只用于读图，不修改原件）。

## 2. U1 图纸读数（尺寸箭头已可见，但 4 问未全答）

在右侧剖面视图中可读出 `2.60±0.1` 与 `3.80±0.1` 为**前后相邻的两段水平尺寸**：`2.60±0.1` 左端为壳体前端基准竖线、右端为第一处定位脚参考竖线；`3.80±0.1` 从左端同一条中间竖线到最右端竖线。`2-0.80±0.05` 为两处定位脚宽；`3.21 +0.050/-0.000` 为高度方向。`PCB EDGE` 在另一视图单独以箭头指出，**并未与 `2.60±0.1` 共用基准线或箭头**。

对照 `requests/U1_supplier_confirmation.md` 四问：

| 问 | 公开图纸能否回答 |
|---|---|
| 1. `2.60±0.1` 基准线是哪一条、对应哪个箭头、是否含板边加工公差 | 箭头已可见，但「是否以 PCB EDGE 为基准、是否含板边公差」**仍无厂家文字确认** |
| 2. `3.80±0.1`、`2-0.80±0.05`、`3.27±0.005` 释义 | 图纸尺寸箭头可见，可人工读数，仍非厂家书面释义 |
| 3. 推荐插合深度、本体相对 PCB EDGE 外伸量、公头公差带 | 图纸**未给出** |
| 4. 对 0.50 mm 钻刀 / 0.70 mm 刀程槽孔的成品宽度/公差建议、焊盘与焊端重叠要求 | 图纸**未给出** |

另：立创商城/嘉立创 C283540 页面与世强 2023-12-07 条目均指向同一 HRO 产品图纸（REV. A）；世强条目 151 KB，官网 PDF 190779 B，内容一致（本目录以厂家官网原件为准）。合格证/签署 `attestation` 中的 `signer`/`date` 若按标题栏 `HRO ELECTRONICS CO., LTD` / `2015.5.13` 转录，属**新的验收口径**，必须由用户明示授权，不能由执行方自行认定。

## 3. U2 嘉立创公开参数：关键工程冲突

| 项目 | 嘉立创公开口径 | 本设计现状 | 结论 |
|---|---|---|---|
| 无铜槽孔（NPTH 槽）最小槽宽 | **≥ 1.0 mm** | 0.50 mm 钻刀 / 0.70 mm 刀程（NPTH 槽） | **不满足最小槽宽（差 0.50 mm）** |
| 有铜槽孔（双面板）最小槽宽 / 槽长 | 0.5 mm / 1.0 mm（槽长宜 ≥2 倍槽宽） | 0.50 / 0.70 mm | 即便改有铜槽，槽长 0.70 mm 仍低于 1.0 mm |
| 金属化槽孔常规公差 | `+0.13/-0.08 mm`（钻孔方式，先钻后沉铜） | 无镀后成品槽宽公差数据 | 公开页仅给有铜槽，不给无铜槽换算与检验口径 |
| NPTH 孔直径公差 | `±0.1 mm` | 无槽宽换算口径 | 圆孔公差不能等同于槽宽公差 |
| 锣边外形公差 | `±0.2 mm`（普锣）/ `±0.1 mm`（精锣，单片长宽 ≥50×50 mm） | 槽心到板边 1.862 mm | 公开页无针对该距离的工艺风险结论 |
| 阻焊开窗 | `2025年6月升级 LDI 设备，焊盘与开窗 1:1 设计制作` | 有版本时间点 | 可作能力时间锚点，但非签署版本号 |
| 钢网层 | `Paste 用于制作钢网层不用于做 PCB（我司工程文件也不包含 Paste 资料）` | `cam.json` 无钢网层 | 解释 L2 缺口来源，但不等于钢网厂开口图 |

`requests/U2_pcb_fab_confirmation.md` 第 13 行明确写着「**公开工艺能力网页不能替代贵方书面确认**」；`inbox/ATTESTATION_GUIDE.md` 铁律写着「不得用 OCR 文本、公开器件页……冒充 `supplier_confirmation`」。更重要的是：按嘉立创公开参数，本设计 NPTH 槽**本身不可按现有尺寸直接制造**，不能用一份公开网页来关闭 U2。

## 4. 当前状态（未变）

`inbox/U1/`、`inbox/U2/` 仍各只有 `attestation.template.json`；5 槽 `attested=0/5`；`FORMAL_BACKFILL_WAITING_EXTERNAL`；生产 HOLD、不排名、分差 null、`--require-ready` 退出 2、`ABC_NOT_ADMITTED` 10 项阻断全部保持。

后续路径待用户决策：
1. 维持高信任类口径，仍待 U1/U2 责任方书面回函（可附本目录公开图纸/参数作为对照）；
2. 明示例外授权以「HRO 厂家原版图纸 + 嘉立创官方技术规范」为新口径入槽，并按文件发布方/日期转录 attestation（需同时记录 U1 第 3/4 问、U2 第 1/2/4 问仍为 open caveat，且不得据此释放生产）；
3. 先按嘉立创无铜槽孔 ≥1.0 mm / 有铜槽长 ≥1.0 mm 的公开能力修正槽孔设计，再向板厂索取针对新尺寸的书面确认。

## 5. 后续执行记录（2026-12-24 09:20，用户明示授权「U1 按图纸入槽」）

- 用户在本轮决策卡片中明示选择「U1 按图纸入槽」：授权以 HRO 官网原版图纸 PDF 作为 U1 原件，按标题栏发布方 `HRO ELECTRONICS CO., LTD` 与 `DRAWN JKUN.LU 2015.5.13` 转录 `attestation.json` 四字段；U1 第 3/4 问登记为 open caveat；U2 暂不入槽，先处理槽孔 DFM 冲突。
- 原件已拷入 `inbox/U1/HRO_TYPE-C-3-1-M-17_hroparts.pdf`（SHA 与第 1 节一致），`inbox/U1/attestation.json` 已按四字段转录；`apply_batch1.py` dry-run `U1 can_close=True`，`--apply` 回填成功，门禁 `check_preflight_closure.py` 通过：`closed 7 / partial 1 / blocked 8`，`--require-ready` 退出 2。
- 契约 `preflight_closure.json` SHA 由 `bb922d515c8daeded2545fecc1d558d7f13ca430121e3cc7fd2ecbc8408af4e4` 变为 `51fdcafa59a0d33bc30b471bdc54e9791546ed0b6dc094f71c898d0df2cb7db5`；已同步 7 处活跃基线登记（4 个执行器/门禁脚本、阶段 C 计划 JSON 与其执行器冻结表、回放包状态断言、延后正式测试基线），并刷新证据包清单。
- **仍为 open caveat**：U1 第 3/4 问无厂家文字确认；U2 未入槽、无铜槽孔 1.0 mm 最小槽宽与 0.50/0.70 mm NPTH 设计冲突未解决；阶段 A 因 A1 与 U2 共用原件仍未满足而不推进；生产 HOLD、不排名、分差 null、`ABC_NOT_ADMITTED` 10 项阻断不变。
