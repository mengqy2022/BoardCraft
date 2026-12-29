# A/B/C 正式回填顺序 SOP（等待责任方原件与实测到位）

**用户决策（2026-12-23 23:14）**：「等责任方原件和实测到位，按正式顺序执行 A/B/C 回填」。
**当前判定**：`FORMAL_BACKFILL_WAITING_EXTERNAL`；5 槽 `attested=0/5`、阶段 B/C 输入 `filled_looking=0/3`、`a3_4_owner_confirmed=false`；**本轮不执行任何回填**，只读固化顺序与就绪判据。

## 复放

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
D="runs/P0-Pulse-R2-BLUE/20261223-2315-p1-2-formal-backfill-sop"
"$PY" -B "$D/check_formal_backfill_readiness.py"             # 只读就绪判定 + 下一步提示
"$PY" -B "$D/check_formal_backfill_readiness.py" --self-test # 9/9 只读探针（合成夹具仅在临时目录）
```

## 固定 8 步正式顺序（不得跳步、不得并行关闭依赖）

| 步 | 阶段 | 到位判据 | 执行 / 门禁 |
|---|---|---|---|
| 1 | 契约批次 1（①②⑥） | `inbox/U1`、`inbox/U2` 原件 + 四字段 attestation；C1b 独立 aging 逐点系列与精确封装码 `...E` 归属官方确认 | `apply_batch1.py` dry-run → `--apply`；C1b 严格口径需用户当次确认 |
| 2 | 契约批次 2/3（③④⑤） | `inbox/3`、`inbox/4`、`inbox/5` 原件 + 四字段 attestation | `apply_batch23.py` dry-run → `--apply`；16 项全 closed 后由提交人改写 `preflight.json` 并同步契约 binding SHA |
| 3 | 阶段 A | A1 板厂能力原件（与 U2 共用版本）、A3-1..3 有来源数值、A3-4 容差责任人明示确认 | 提交人按正式流程回填阶段 A 状态；`p1_2_stage_gate` 的 3 项转 ok |
| 4 | 阶段 B | `sourced_inputs.json` 与 `quantity_extraction.json` 由责任人填妥，三项关键量取自真实 Elmer 原始输出 | `stage_b_runner.py --run` → `validate_solve_result` → 提交人回填骨架 B 状态与 results |
| 5 | 阶段 C 成果包 | C1 DFM / C2 实测原始文件 / C3 EMC 与热材料及签署 attestation，`result_package.json` 由责任人填妥 | `stage_c_result_runner.py --run` dry-run → 提交人显式 `--emit-to .../stage_c_results` → 复放 `p1_2_stage_gate` |
| 6 | 阶段 C 计划 | C1 共同制造条件双方确认、C2 六测点实测与原始数据、C3 五项前置全冻结 | 提交人按正式流程回填 `stage_c_plan.json` 的 `c_items` 与 status |
| 7 | 放行门禁 | 前 6 步全部人工确认完成 | 提交人正式改写 `preflight.json`、同步契约 binding SHA → `pulse_preflight.py --r2 --require-ready` 退出 0；`replay_all.py`、244 项单测、证据包清单全通过 |
| 8 | P1-3 讨论 | A/B/C 总准入 admitted 且 `ranking_blockers` 清零、B 组对照 waive 由用户明示 | 用户当次决策是否进入排名/分差与 P1 功能开发；本 SOP 不自动放行 |

**依赖说明**：① ② 的板厂能力版本与阶段 A1 / C1 共用同一份原件，不得各填一份不一致的复印件；C3 的五项前置依赖 A1/A3/B/C1/C2 全冻结；阶段 C 成果包通过验收 ≠ 阶段 C 计划关闭。

## 就绪判据与只读性质

- 5 槽只读检查 `attestation.json` 四字段（非占位、`YYYY-MM-DD`、64 位小写 hex）、原件在同目录且 SHA 实测一致、不得用 `*.template.json` 冒充；**不替代**各 apply 脚本的正式校验。
- 阶段 B/C 三份输入文件只做「是否存在 / 是否仍含占位符」的只读判断；有填充外观时仅标 `EXTERNAL_INPUTS_DETECTED_VERIFY_MANUALLY`，仍须由归属执行器与责任人验收。
- 探针 **9/9 PASS**：真实工作区判 `FORMAL_BACKFILL_WAITING_EXTERNAL`、5 槽未签署、8 步顺序齐备、禁止捷径齐备、读前后 7 份关键文件 SHA 不变、真实 inbox 无 `attestation.json`、隔离目录模板冒充被拒 / 完整合成槽位被识别 / SHA 不符被拒。

## 禁止捷径

1. 不得代签或构造 `attestation`；5 槽高信任类必须由责任方原件与签署信息落盘。
2. 不得用占位符模板、请求作业单、OCR、设计复算、族级典型曲线或公开器件页冒充责任方原件或来源值。
3. 不得猜测/推定 `effective_uf`，不得把场求解、插算或估算冒充实测。
4. 不得直接改 `production_release` / `hardware_tested` / `preflight.json` 绕过 `--require-ready`。
5. 不得把「离线主体就绪」或「机器门禁通过」说成 BLUE 回流已证实、DFM 批准或 `ABC_ADMITTED`。

## 边界

本轮仅新增只读 SOP 与就绪检查器、同步交接文档；**未执行任何回填**，未改契约、`preflight.json`、5 槽原件、阶段 A/B/C 计划或骨架、候选 26 PCB、工具源码、全局 Skill 与安全策略；未调 EDA 写操作、未代签、未填 `effective_uf`；未提交未推送。生产 HOLD、不排名、分差 null、`--require-ready` 退出 2、`ABC_NOT_ADMITTED` 10 项阻断不变。
