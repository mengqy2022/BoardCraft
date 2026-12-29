# P0.3-04 · 关闭 `counts_collision_mutated_pcb` 结构性残留

用户指令：「把 counts_collision_mutated_pcb 也一起修了」。执行主体 WorkBuddy，**自测、非独立复核**；候选 26、原版未改，未重布线、未降门槛。

## 1. 漏洞根因（复现确认）

- 上游 CLI 首检脚本 `20261222-0915-r2/eda_first_pass.js` 的 `value` 只有 `pcb_uuid / rebuilt / drc / rat / counts / ok`，**无内容摘要**。
- `tools/blue_teardrop_rebuild.py` 的 `bind_first_pass` 把信封包一层，外层 `pcb_sha256` 由 **bind 时工具自己**从传入 PCB 计算；`_verify_envelope` 只核 `pcb_uuid` 与聚合 `counts`。
- 因此「改一条 LINE 坐标（lines 仍 199、vias 48、pours 2、pads 147）→ 用旧首检对新 PCB 重新 bind」时，内层 uuid/counts 全匹配、外层 SHA 被重算为新 PCB 的，旧首检被洗白。第三轮红队 T2 记为 `FALSE_PASS`。

## 2. 修复（上游契约 + 门禁双向核对）

| 文件 | 改动 |
| --- | --- |
| `tools/first_pass_probe.py`（新增） | 宿主侧 **seal**：CLI 返回后立即用被检查 PCB 的字节算 SHA-256，写入 `value.pcb_sha256`；先核 `pcb_uuid`/`counts`，已有摘要时拒绝异版或畸形值，幂等。EDA 编辑器内 `getDocumentSource()` 是裁剪视图，无法可靠哈希磁盘文件，故摘要由宿主侧产出而非 JS。 |
| `tools/blue_teardrop_rebuild.py` | `_verify_envelope` 强制 `value.pcb_sha256` 为 64 位小写 hex 且等于 `_identity(pcb)["pcb_sha256"]`，否则 `inner_sha_missing` / `inner_sha_mismatch`；bind 与 validate 双向生效。docstring 说明外层 SHA 不足以关闭本漏洞。 |
| `tests/fixtures/p03/first_pass_{A,B}.json` | 按新契约注入合法摘要：A=`0f8c4bad…`（PCB_A）、B=`3961f7fc…`（PCB_PRE），仅改 `{"ok"` 行，保留 CLI 报错行等原始捕获特征。 |
| `tests/test_p03_gates.py` | 新增 10 项：`counts_collision_mutated_pcb_bind_rejected`、摘要缺失/错值/格式（短、大写、带前缀）、seal 后 bind/rebuild 正例；新 `FirstPassSealGate` 5 项（摘要匹配、幂等、错版拒绝、异版/畸形已有摘要拒绝）。 |

`SCHEMA` 仍为 `p03-first-pass-v1`，但 `value.pcb_sha256` 现为必需字段——即 HANDOFF 所记的「上游首检契约变更（加内容摘要）」。

## 3. 验证结果（全部 PASS）

- 新契约探针 `probes/verify_counts_collision.py`（复用红队 T2 构造、真实 `B_c26` 工程）：
  - `legacy_unsealed_capture` → **rejected** `inner_sha_missing`
  - `seal_matches_pcb` → `0343af426f…`（与 `gerber_consistency_B.json` 的 `pcb_sha256` 一致）
  - `sealed_bind_and_rebuild` → PASS（added=0，B_c26 已有泪滴）
  - `counts_collision_setup` → counts 不变、`sha` 已变
  - **`counts_collision_mutated_pcb` → rejected `inner_sha_mismatch`**（红队 `FALSE_PASS` 转正）
  - `bound_record_on_mutated_pcb` → rejected `pcb_sha_mismatch`
  - 机器结果 `probes/verify-results.json`：`overall=PASS`、`false_pass=[]`
- 定向 23 项 OK；**全套单测 231 项 OK**（原 221 + 新增 10）。
- **独立副本** `/e/Temp/BC-p0304-RrO3wW/BoardCraft` 复跑 231 项 OK、0 ERROR（`probes/standalone-suite.log`）。
- 规则门禁 PASS；`quality.py --check` 83/83、veto []、HOLD；`electrical.py --check` 140 pins / 5 paths、HOLD（日志在 `probes/`）。
- 旧红队脚本 `20261222-1530-redteam/probes/redteam.py` 使用**未 seal 的历史捕获**，新契约下其 teardrop 段会在 `bind` 处被阻断；属契约升级的预期表现，未改写历史脚本与历史结果。

## 4. 边界与未验证项

- 本轮是自测，不冒称 Codex/第三方跨主体独立复核；`SCHEMA`/字段契约升级后，历史未 seal 的首检捕获不再可用，需重跑 CLI 首检并 seal 才能产生新证据。
- CLI live 仍被 `WMIC.exe` Program Blacklist 阻断（`SPAWN_OWNER_FAILED / EPERM`），**未取得真实 EDA 首检 / live DRC**；seal 流程只在宿主侧用真实历史 PCB 字节与真实 CLI 捕获验证，未连接客户端。
- V07/V09 对候选 26 仍 BLOCKED；`ranking_blockers` 非空、preflight 四组未闭环、共同制造条件与 BLUE 场求解未验证。生产 HOLD、不排名、分差 null；候选 26、原版、全局 Skill、安全策略未改。
