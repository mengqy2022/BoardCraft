# 主线 A/B 的 0.60×1.20 槽孔最小裕度修正（主线合入）

**日期**：2026-12-24 11:32–12:11
**结论**：`MAINLINE_MERGED_REGISTRATIONS_CONVERGED_PRODUCTION_HOLD`
**范围**：把隔离候选 `20261224-0950-slot-060-revision` 已验证的同一 4 处补丁应用到参赛版 A、候选 26 B，同步主线 profile，并把整条冻结证据链的"当前实测 SHA 绑定"收敛到新基线。生产 HOLD、不排名、分差 null、阶段 A 未推进、U2 `blocked` 均不变。

## 1. 用户指令与前提

- 用户「把同一 4 处补丁应用到主线 A/B 并同步 profile」「请继续完成未完成的任务」；此前已完成 WMIC 黑名单解除、`lceda-pro` 桥接恢复（`doctor connected:true` / `bridgeVersion 4.1.128.eafc08c8`）、隔离候选实时 EDA DRC + Gerber 导出通过。
- 补丁定义（与 `20261224-0950-slot-060-revision/revision_patch.py` 完全一致）：USB1（TYPE-C-31-M-17）外壳 4 个金属化槽 PAD `e35..e38` 的 `PAD.hole.height` 由 `19.685 mil (0.50 mm)` → `23.622 mil (0.600 mm)`；`hole.width=47.2441 mil (1.20 mm)`、`defaultPad=39.3701×66.9291 mil (1.00×1.70 mm)`、`plated=true`、`relativeAngle=90` 及全部坐标/走线/过孔/铺铜/泪滴不变。

## 2. 实际改动的源文件（均有备份）

| 文件 | 旧 SHA | 新 SHA | 改动 |
|---|---|---|---|
| A 参赛版 `examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2` | `0ee4813d…` | `ad55990d24eb561c070ba0b49fb686650d506806d73abc50fbeeb432243a050f` | 4 处 `hole.height` |
| B 候选 26 `20261222-2046-v07-v09/pcb/PCB1.epcb2` | `0343af42…` | `2e186399c2d2df3456c3bb820daac289cdf39eb3c32e5c9359c0058f2a280ab3` | 4 处 `hole.height` |
| `profiles/pulse-land-patterns.json` | `9a197100…` | `ca9b770b8049078a3a7d069704a51e0f591c1d66ffb615b2088876473c605f8c` | C283540 的 4 行 `OVAL_SLOT` 槽宽 `0.5→0.6` + `slot_width_revision` |
| 原理图 `.../sch/Main/P1.esch2` | `eac30833…` | `9313c6a60c771796dd1d43978d4d219b41c40cd088a64fd5b6eb256ef3fb0e48` | 内嵌 USB1 封装同 4 处 `hole.height`（闭环必需） |
| `evidence/layout/layout.epcb2` | `54f147d8…` | `9aa64ce9d7261d575f105b402b0d46dbb63070b40a32d2e01134e713afb659d7` | layout 阶段中间态快照同 4 处 |

**为什么多了两处**：`pulse_revision.check_revision` 要求 PCB 内嵌封装与原理图页内嵌封装逐字段相等，且 layout 阶段 PCB 也必须匹配当前 drawing profile；实测差异恰好各为 4 处 `hole.height`，无其他叶子差异。这是同一封装定义在其他嵌入副本/阶段快照上的同字段补丁，不是新设计决策。

- A/B/profile 前置状态经 `--verify-only` 校验：A/B 各恰好 4 处旧串、0 处新串，profile 4 行 `OVAL_SLOT` 槽宽 0.5。
- profile 同步采用直接写入隔离目录已验证的 `pulse-land-patterns.rev.json` 字节（两者均为 CRLF），保证与隔离候选逐字节一致。
- `land_patterns.inspect(A, P, required=USB1/LED1/SW1/SW2)` → `matched / 24 pads / differences 0`；`patched A == 隔离候选 PCB` 逐字节成立。

## 3. 派生证据与登记收敛（只同步"实测 SHA 绑定"，不改判据状态/attestation/结论）

| 步骤 | 工具/脚本 | 内容 |
|---|---|---|
| 1 | `apply_mainline_patch.py` | 幂等补丁 + profile 同步 + 前后 SHA 断言，产出 `merge.json` |
| 2 | `build_equivalence_v2.py` 的 `signatures()` | 新 B 的规范化全字段签名 8 类 `by_type`、`overall`、`record_counts` 与 `equivalence-v2.json` 登记**完全一致**（补丁只改 PAD 记录，不在签名覆盖的 8 类内） |
| 3 | `sync_registrations.py` | 57 处"当前 PCB SHA"绑定/活跃基线常量同步（A 侧 22、B 侧 35），产出 `registration_sync.json` |
| 4 | `pulse_preflight.py --r2 --write` | 重生成 `preflight.json`（`4ffde6de…`） |
| 5 | `electrical.py --refresh-suite` | 重生成电气 suite 与展示页 |
| 6 | `land_patterns.inspect` 重算 | 重生成 `patterns.json`（`profile_sha256` 与 USB1 槽宽 `actual/target.drill_w` 内容级更新） |
| 7 | `finish_mainline_merge.py` | 19 处 sch SHA 绑定 + 契约 15 处证据引用 + 两份 stage 记录 15 处 artifacts SHA |
| 8 | `converge_registrations.py` | 迭代收敛 artifacts / 契约证据绑定，直到 `remaining_drift=[]` |
| 9 | `route_rules.select` 重算 | `rules.json` / `layout/rules.json` 的 `inventory_sha256` 内容哈希 |
| 10 | `sync_baselines.py` | 10 轮迭代同步 23 个活跃脚本/绑定链文件里的文件 SHA 常量（映射从 `backup/` 自动生成），`deferred_to_formal_test.py` 的 `stage_abc_gate` 常量单独收尾 |
| 11 | `quality.py --refresh-suite` / `--check` | 重生成质量 suite（R2 83/83 点、coverage 92.2%、veto []） |

**历史留证一律未改**：`runs/` 下历史结果 JSON、codex/second-party 包、`review/` 展示页之外的历史产物、`HANDOFF.md`、隔离候选目录、本轮 merge 报告。所有被改文件在 `backup/` 下有改版前副本。

## 4. 最终实时 EDA 证据

`runs/P0-Pulse-R2-BLUE/20261224-1155-mainline-a-final-live-drc/`：`quality.py <主线A> --live --plane`，CLI `JLCEDA Pro 4.1.128.eafc08c8`，method `CLI copy / rebuildAllCopperRegions / check(true,false,true) / getRatlines`。

- `cli.json.sources` 中 `pcb/PCB1.epcb2 = ad55990d…`（新 A）、`sch/Main/P1.esch2 = 9313c6a6…`（新 sch），与主线实测一致。
- `sch.drc=[]`、`pcb.drc=[]`、`rat.total=0`；36 器件 / 140 脚 / 22 网、走线 200、过孔 48。
- `Gerber_BottomLayer.GBL` 37,488 B，SHA `4c6c976b…` 与 `cli.json.gbl_sha256` 一致。
- 质量 51/51 点、coverage 51.0%、`veto=[]`、`production HOLD`。

**观察**：三次 headless 运行（隔离候选 `9527b6fe…`、11:40 主线 A `b1d74c9d…`、本次 `4c6c976b…`）的 GBL SHA 各不相同，但四个 `sources` 文件、DRC/飞线/网表/质量点全部一致；差异来自临时副本中 `rebuildAllCopperRegions` 重铺铜的非确定性，不影响 DRC 结论，但**不能把某次 GBL 当作可复现的制造级导出**。

## 5. 全链回归（收敛后实测）

| 检查 | 结果 |
|---|---|
| `evidence_pack_manifest.py` / `verify_evidence_pack.py` | 472 文件 / **472/472 ok**，missing=0、mismatch=0 |
| `replay_all.py` | `PASS_REPLAY_ONLY`：26 artifacts / 9 evidence / 7 gates 全 PASS、hold=OK |
| `p1_readiness.py`（3.14 Python） | `READY_FOR_OFFLINE_DEVELOPMENT \| BLOCKED`，contract=`7725b866f812`、non_closed=9、slots_empty=4/5 |
| `engineering/tools/check_pcb_rule_gate.py` | OK |
| `p1_2_stage_gate.py` | `ABC_NOT_ADMITTED`，blocking=10、`binding_chain ok=True`、`production_hold ok=True`；`--self-test` **17/17 PASS** |
| `check_v09_review.py` | OK（六类、证据键、artifact 新鲜度、数值可复现） |
| `check_preflight_closure.py` | OK（4 组 16 判据，closed 7 / partial 1 / blocked 8；无伪造关闭） |
| `project_gate.py --recompute` | `BoardCraft_F_Pulse_R2 ok / offline design review`（routing/layout/final/engineering 全 ok） |
| `quality.py --check` / `electrical.py --check` | 均 exit 0，production HOLD |
| `stage_a_input_runner.py --self-test` | 27/27 PASS |
| `stage_c_result_runner.py --self-test` | failed=0 |
| `deferred_to_formal_test.py` | `DEFERRED_TO_FORMAL_TEST_POLICY_ACTIVE` deferred=13 / not_deferred=5 / **errors=0** |
| `check_formal_backfill_readiness.py` | `EXTERNAL_INPUTS_DETECTED_VERIFY_MANUALLY`（attested=1/5） |
| `pulse_preflight.py --r2 --require-ready` | 退出 **2** |

注：`p1_readiness.py` 用 FreeCAD 自带 Python 跑时 `sys.executable` 触发 shapely ABI 不匹配，会显示 `BLOCKED_DEVELOPMENT`；以 `D:/software/Programming/python.exe`（3.14）+ `PYTHONPATH=E:/Temp/BoardCraftGeometry` 为准，结果为上表的 `READY_FOR_OFFLINE_DEVELOPMENT`。

## 6. 未验证 / 未关闭项（诚实边界）

- **U2 仍 `blocked`**：`inbox/U2/` 无板厂签署原件与 `attestation.json`；X 向 0.20 mm 环宽、镀后成品槽宽公差/换算/检验口径、能力版本号与生效日期仍待板厂书面确认（`fab_confirmation_request.md` 是请求而非回函）。
- **U3 仍待样件实测**：下排槽心到板边 1.8616 mm，比 HRO 原厂图示 2.60 mm 近 0.7384 mm。
- **CAM 制造包未重导出**：`Pulse_R2_Review.zip` 仍是改版前一键 CAM 归档，其 `Drill_PTH_Through.DRL` 对应 0.50 mm 槽宽；`project_gate --recompute` 只校验钻孔计数/G85 数量/丝印，不校验槽宽刀具直径，故离线几何链通过不等于制造级导出已随新槽宽重录。
- 阶段 A/B/C 未推进（10 项阻断）；`effective_uf` 全 null；生产 HOLD、不排名、分差 null、`--require-ready` 退出 2、未提交未推送。
- 主线合入通过的是**设计与离线证据链**，不是样件/实测/供应商确认，也不构成投板放行。

## 7. 下一步（按 SOP）

1. 板厂按 `20261224-0950-slot-060-revision/fab_confirmation_request.md` 回函并留签署原件 + SHA-256 后入 `inbox/U2/`，按正式流程回填 `attestation.json`（不得由执行方代签）。
2. 重导出当前版一键 CAM / Gerber 包并逐项复核钻孔文件中 0.60 mm 槽宽命令，补齐制造级导出证据。
3. 按 SOP 第①步（U2）→ 第③步（阶段 A）顺序推进；U3 与 A3-1..3 来源值、A3-4 责任人确认仍须到位。

## 8. 目录文件

`apply_mainline_patch.py`、`sync_registrations.py`、`finish_mainline_merge.py`、`converge_registrations.py`、`sync_baselines.py`（均可 `--verify-only` / `--apply`）、`merge.json`、`registration_sync.json`、`merge_finish.json`、`converge.json`、`baseline_sync.json`、`backup/`（改版前全部副本）、`README.md`、`verdict.json`。
