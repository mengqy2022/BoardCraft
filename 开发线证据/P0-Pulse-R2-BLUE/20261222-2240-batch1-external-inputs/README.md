# 批次 1 · 外部输入补齐（① ② ⑥ / 目标 U1 U2 C1b）

**结论：批次 1 的可合法执行部分已做完；U1 / U2 因缺责任方签署原件本轮不能关闭，C1b 取得厂家官方逐点曲线并可插算 5.25 V / 3.37 V 偏压点，但按验收口径仍缺老化逐点系列与精确封装码归属，故不擅自置 closed。门禁仍为 16 项（closed 6 / partial 2 / blocked 8）、`--require-ready` 退出 2、生产 HOLD。**

正在使用 boardcraft-contest v1.0.0（底座 boardcraft v3.0.2）；本次适用制造核验与证据归档 / P1-1 批次 1。

## 为什么 U1 / U2 不能由本轮"关掉"

U1、U2 的 `evidence_type=supplier_confirmation`，属高信任类；`check_preflight_closure.py` 要求关闭时证据里必须有 `attestation{signer,date,original_sha256}`，且 `blocked` 状态不得携带 attestation。签署方必须是连接器供应商/厂家 AE 与 PCB 板厂。由执行方代签、把 OCR/公开器件页/设计复算冒充书面确认，或把 partial 直接写 closed，都是契约明确列出的禁止捷径。因此本轮产出的是**可直接发出的请求作业单 + 可验真的回填槽位与脚本**，原件到位后一条命令完成关闭。

## 本轮实质进展：⑥ 的厂家官方逐点曲线

从 Samsung Electro-Mechanics 官方 weblib 规格书页内嵌的 `datasheetData` 抽取（非第三方规格书示例曲线）：

| BOM 精确料号 | 官方料号族 | DCBias 点数 | x 范围 | 自身轨偏压 | 插算 DeltaC(%) |
| --- | --- | --- | --- | --- | --- |
| CL21A475KAQNNNE（C1） | CL21A475KAQNNN | 111 | 0–25 V | 5.25 V | 约 -33.96 |
| CL21A106KAYNNNE（C3） | CL21A106KAYNNN | 121 | 0–25 V | 3.37 V | 约 -31.40 |

同时取得 TCC、ACVolt、RippleCurr、|Z|_R 逐点系列；条件由页内字段给出（`dsDcFre=1000`、`dsDcSign=1.0`、`degC=25`、`tccType=X5R`）。源 HTML 与抽取结果留 SHA-256。这把 C1b 从"只找到官方图表入口"推进到"取得逐点数据并可插算两个偏压点"，并为 C1c 提供可追溯插算基础。

**仍不满足 C1b 验收口径的部分**（故未 closed）：无独立老化（aging）逐点系列；官方图表为族级口径且标注典型数据、可变更；精确封装码 `...E` 的归属需厂家确认；第三方托管的规格书 PDF 里 DC Bias 是 "Sample: X5R 10uF, 6.3V" 示例曲线，不能用于插算。且按铁律不得用这些数据直接填 `preflight.json` 的 `effective_uf`。

## 产物

| 文件 | 用途 |
| --- | --- |
| `requests/U1_supplier_confirmation.md` | ① 发给连接器供应商/厂家 AE 的 4 项正式问题与回传验真要求 |
| `requests/U2_pcb_fab_confirmation.md` | ② 发给 PCB 板厂的成品槽宽公差/能力版本确认请求 |
| `requests/C1b_datasheet_request.md` | ⑥ 已取得项、剩余缺口与关闭口径决策点 |
| `batch1_inputs_manifest.json` | 三类输入的 owner/for/类型/attestation 要求/inbox 槽位/当前缺口 |
| `extract_official_curves.py`、`c1b_official_curves.json` | 官方逐点曲线抽取（可复放）与固化证据 |
| `probes/samsung_weblib_*.html` | 两个官方页面留证（SHA 见 `web_search_results.json`） |
| `web_search_results.json` | 本轮公开检索查询、条目、能证明/不能证明、失败与 caveat |
| `apply_batch1.py`、`batch1_result.json` | 只读 dry-run 与 `--apply` 回填（校验原件 SHA + attestation，改契约后重放门禁，失败回滚） |
| `inbox/U1/attestation.template.json`、`inbox/U2/attestation.template.json` | U1/U2 attestation 填写模板（严格 4 字段，占位符不会被脚本误判为可关闭） |
| `inbox/ATTESTATION_GUIDE.md` | 填写 4 步、SHA 求法、字段校验规则、报错对照、铁律与槽位口径修正留证 |
| `probes/probe_attestation_template.py`、`probes/probe_attestation_template.json` | 模板正反探针（复用真实 `validate_inbox` 逻辑，隔离临时目录，不动真实槽位与契约） |
| `verdict.json` | 机器可读结论 |

## 回填与关闭方法（原件到位后）

1. 把责任方原件放入 `inbox/U1/` 或 `inbox/U2/`，复制同目录 `attestation.template.json` 为 `attestation.json`，按 `inbox/ATTESTATION_GUIDE.md` 填 4 个字段：`{"original_file":"...","signer":"...","date":"YYYY-MM-DD","original_sha256":"<64位小写hex>"}`（SHA 必须由 `sha256sum` 实测）。
2. `python -B runs/.../20261222-2240-batch1-external-inputs/apply_batch1.py` 先 dry-run 看可关项；确认后加 `--apply`（如用户已明示接受 C1b 族级口径，再加 `--accept-c1b`）。
3. 脚本只回填通过校验的 criteria，更新 `status_counts`/`expected_exit_now`，调用 `check_preflight_closure.py`；门禁失败则恢复契约原字节。
4. 全部 16 项 closed 后，才由提交人正式改写 `preflight.json` 并同步刷新契约 `binding` 的 SHA 与生产状态字段，复放 `--require-ready` 至退出 0。

## 门禁与回归（本轮实测）

- `check_preflight_closure.py` **OK**：4 组、16 项、`{'blocked': 8, 'closed': 6, 'partial': 2}`、无伪造关闭、expected exit 2。
- `check_pcb_rule_gate.py` **OK**；`pulse_preflight.py --r2 --require-ready` 实测**退出 2**。
- `apply_batch1.py` dry-run：**U1 / U2 / C1b 的 `can_close` 均为 false**，原因分别为 `inbox/U1/attestation.json missing`、`inbox/U2/attestation.json missing`、需 `--accept-c1b` 口径决策（23:05 修正槽位口径后复放）。
- 纯标准库定向单测：`test_check_preflight_closure.py` 10/10 OK、`test_check_v09_review.py` 3/3 OK。
- **全套回归本轮未能复现 244 项 OK（环境问题，非代码回归）**：当前 `python` 为 3.13.14，而 `E:/Temp/BoardCraftGeometry` 的 shapely 为 `cp314` 编译扩展（`_geos.cp314-win_amd64.pyd`），`unittest discover` 出现 7 个 loader ImportError 与 2 个 FAIL（含 `No module named PIL`），`quality.py --check` / `electrical.py --check` 亦报 `No module named shapely`。本轮**未改 `contest/BoardCraft` 任何工具/测试源码**，22:18 记录的 244 项 OK 结论不受本轮改动影响；但"本轮复放全套回归"列为未验证项，需恢复匹配的 Python 3.14 环境后重跑。

## 边界

22:56 按用户「C1b 严格口径」决策，仅向 `preflight_closure.json` 追加 C1b 官方曲线 evidence、收窄 `remaining` 与 `batch1_updates`（status 仍 partial、status_counts 6/2/8、expected exit 2 不变，契约 SHA `bfec9775…` → `bb922d51…`，`register_c1b_evidence.py` 可复放、门禁失败自动回滚，改前快照在 `probes/closure_before_c1b_register.json`）；`batch1_inputs_manifest.json` 的 `binding.closure_contract.sha256` 与 `verdict.json` 的 `closure_change` 已同步刷新。未改 `preflight.json`、`bom.json`、`purchase.csv`、工程 PCB、工具源码、全局 Skill 与安全策略；未调 EDA 写操作；未构造任何 attestation；未提交、未推送。设计侧复算、公开资料入口与厂家典型数据不构成共同制造条件或实测。生产 HOLD、不排名、分差 null；四组实质关闭、批次 2/3、BLUE 场求解、实测/EMC/热/DFM、`ranking_blockers`、材料授权与 `SOURCES.md` 澄清、组织意义独立复核仍待处理。

**下一步决策点**：① ② 的签署原件何时/如何提供（U1/U2 填写模板与 `inbox/ATTESTATION_GUIDE.md` 已就绪，照填后 dry-run → `--apply`）；⑥ 按 22:56 用户决策保持严格口径，继续补老化逐点系列与精确封装码归属确认，补齐后仍需当次确认才 closed。或先做 P0-4 提交推送（需当次确认）。

**23:05 补记（模板与槽位口径修正）**：`apply_batch1.py` 原按输入 id 查 `inbox/1|2/`，与 manifest/作业单/本文档/HANDOFF 全部写明的 `inbox/U1|U2/` 不一致，照文档放原件不会被读到；已改为按判据 id 并与文档统一（`--apply` 校验/回填/回滚逻辑未改，改前快照 `probes/apply_batch1_before_inbox_fix.py.bak`，SHA `ef9df5a7…` → `356a23f4…`）。新增两份模板、`inbox/ATTESTATION_GUIDE.md` 与 `probes/probe_attestation_template.py`（正反探针 PASS：占位符拒绝 2/2、填好接受 2/2）。契约 SHA `bb922d51…` 未变、门禁仍 OK、`--require-ready` 仍退出 2；U1/U2 仍待责任方原件，本轮未构造任何 attestation。
