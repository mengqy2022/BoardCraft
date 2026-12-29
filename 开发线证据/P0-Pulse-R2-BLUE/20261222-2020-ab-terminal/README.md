# P0.3 第 10 项 · 新契约下完整 A/B 终检链路复验（全新目录）

- 时间：2026-12-22 20:17–20:25 GMT+8。 boardcraft v3.0.2；适用 P0.3 第 10 项 A/B 验收、V08 双门槛、V07/V09 阶段边界。
- 用户指令「接着跑完整 A/B 终检链路」，前提为已选路径 A（用户手动开 GUI 客户端，未改安全策略）。
- **结论：完整链路 PASS**（`verdict.json` 的 `overall=PASS`）。A/B 两侧均完成首检并 seal、bind、适用泪滴（B）、重铺、保存、关闭重开、终检、140 逻辑脚/UID、飞线与 GBL 记录；全套 231 项回归与四组离线门禁通过。**生产 HOLD、不排名、分差 null 不变。**

## 一、链路口径与三个必记的环境坑

编排脚本 `run_ab_terminal.py` 落盘可复现，串行跑 A、B 两侧，每侧只开一个 headless 会话，`session close --destroy` 全部清理。历史目录 `20261222-0915-r2/` 只读，所有产物在本目录。

1. **文档 API 就绪延迟**：headless 会话刚打开时 `getAllPcbsInfo` / `getAllSchematicPagesInfo` / `getAllSchematicsInfo` 全返回 `undefined`（`diagnose.py` 实测，约 3 秒后有数据）。直接跑业务脚本的 `pcbs[0]` 报 `EXECUTION_ERROR: Cannot read properties of undefined (reading '0')`。解法：`scripts/activate.js` 轮询 20×500ms + `openDocument` / `waitForDocumentReady` / `activateDocument`，每个会话打开后先执行。这是 `live_pulse.py` 里已有的成熟前置。
2. **目录工程双向同步会改写副本**：`eda_first_pass.js` 内的 `rebuildAllCopperRegions()` 会把副本 PCB 落盘改写（A 从 `0f8c4bad…` → `dfc59441…`），而聚合 `counts` 完全不变——正是 `counts_collision` 的现实版。若首检后才从副本读字节去 seal，等于把旧首检绑到新字节。解法：**首检前冻结输入快照** `A_first_pass_input.epcb2` / `B_first_pass_input.epcb2`，seal / bind / rebuild 全部以快照为唯一输入；后续 final / reopen 才走被改写的副本。
3. **`sys_FileSystem.saveFile` 在本环境不落盘**：`eda_reopen_check.js` 返回 `gerber.saved` 与 size，但磁盘上没有文件。解法：同一会话再跑 `scripts/eda_gerber.js` 取 `getGerberFile` 返回 zip 的 base64，宿主侧解码写入 `<side>-bottom.GBL`；校验 `PK` 头与长度。历史同批脚本即为此用途。

两次中间失败留证：`../20261222-2011-ab-terminal/` 的 `verdict_failed_first_attempt.json`、`verdict_failed_second_attempt.json`；本目录的 `verdict_failed_gerber_save.json`、`verdict_failed_field_name.json`（后者是编排脚本取了旧版 `endpoint_coverage` 字段名，非证据问题）。

## 二、A/B 逐步结果

| 步骤 | A 原版 | B 候选 26 |
|---|---|---|
| 原生格式门禁 | 0 error / 0 warning | 0 error / 0 warning |
| 输入快照 SHA-256 | `0f8c4bad…` | `3961f7fc…`（加泪滴前，50 泪滴） |
| 首检 DRC / 飞线 | 0 / 0，counts 200/48/2/147 | 0 / 0，counts 199/48/2/147 |
| seal + bind | `p03-first-pass-v1`，sha `0f8c4bad…` | 同契约，sha `3961f7fc…` |
| 适用泪滴 | 不适用（4 个 BLUE 原样） | **rebuild 新增 5 个 BLUE 泪滴**，覆盖后 sha `68658392…` |
| 重铺 + 保存 | DRC 0 / 飞线 0，saved=true | DRC 0 / 飞线 0，saved=true |
| 关闭重开终检 | sch 140 / pcb 140，`pins_match=true`，飞线 0 | 同左，counts 199/48/2 |
| GBL 导出 | 11,448 B，`bfd64281…` | 11,516 B，`c6486bb3…` |
| Gerber 一致性 | `pass_gate=true`，failures/pending 空，27 线段 / 48 过孔 | `pass_gate=true`，failures/pending 空，26 线段 / 48 过孔 |

`pcb_uuid` 两侧同为 `3f1ac29b33a177de`，`project_uuid=0819f05c4eef4c71ace90d822a990e87`，CLI 版本 `JLCEDA Pro 4.1.128.eafc08c8`；四文件 `sources` 与 `cli-profile.json` 一致。

## 三、回归与会话清理

- `python -B -m unittest discover -s tests -p "test_*.py"`：**231 项 OK**（64.167s）。
- 规则门禁 PASS；`quality.py --check`、`electrical.py --check` 五份归档复算 PASS、production HOLD。
- `session list`：仅用户窗口 `origin:user, status:alive`；其余 CLI 会话全为 `status:closed`（已 destroy），无残留活动窗口。`doctor` 仍 `connected:true / versionMatch:true`。

## 四、边界（不能越界陈述）

- 本轮关闭的是 **P0.3 第 10 项 A/B 终检链路本身**（旧契约未 seal 的首检捕获不再可用，本轮全部重跑并 seal），不等于 P0.3 关闭：仍缺 Codex/第三方组织意义上的独立复核。
- **V07 仍 BLOCKED**：只读复现候选 26 的 stage-final 门禁仍是 `pcb artifact must be the current source passed with --pcb`；现有阶段记录绑定原始 F R2，缺候选 26 绑定的 stage 记录、逐器件装配净空与逐电源脚物料/有效容量依据。
- **V09 仍 BLOCKED**：PI/SI/EMC/THERMAL/FAB 六类当前修订证据、BLUE 近端回流/EMC 场求解、共同制造条件与分差仍 pending；离线 quality/electrical 只是设计数据复核。
- `ranking_blockers` 非空、`pulse_preflight --require-ready` 四组未关闭；材料归属授权确认与 `SOURCES.md` 声明澄清仍为独立决策项。
- 生产 HOLD、不排名、分差 null；本轮未改工具源码、候选 26、原版、全局 Skill、安全策略；**未提交、未推送**。

## 五、下一步

1. 为候选 26 新建绑定其当前 PCB 的 V07 stage 记录，补逐器件装配与逐电源脚依据；补齐 V09 六类当前修订证据。
2. 交回 Codex/第三方做组织意义上的独立复核，确认共同制造条件。
3. 证据齐全后再谈分差、排名与 P1；在此之前生产 HOLD。

## 六、目录清单

`run_ab_terminal.py`、`diagnose.py`、`diagnose_gerber.py`、`verdict.json`；`A/`、`B/` 独立副本；`A_first_pass_input.epcb2`、`B_first_pass_input.epcb2`；`A_sealed.json`/`B_sealed.json`、`A_bound.json`/`B_bound.json`、`B_teardrops.epcb2`；`A-bottom.GBL`/`B-bottom.GBL`、`gerber_consistency_A.json`/`gerber_consistency_B.json`；`scripts/`（activate、first_pass、final、reopen_check、gerber、diag_api）；`captures/`（各步 CLI 原始捕获信封）。
