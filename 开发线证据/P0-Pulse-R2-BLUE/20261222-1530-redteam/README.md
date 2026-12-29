# P0.3 第三轮红队自测（Codex 断额度后由 WorkBuddy 接手）

> **性质：自测（self-test），不是独立复核。** Codex 已无额度，无法担任第二方复核。
> 本轮由修复方自己用新反例攻击自己的门禁，结论只对"发现的漏洞"有效，**不能替代
> Codex 的独立复核**。如需正式放行，仍须第二方独立复核。

- 生成时间：2026-12-22 15:30 GMT+8
- 前置状态：`20261222-1500-r2/` 第二轮修复已回交，Codex 未再留复核目录即断额度。
- 约束：候选 26 保留、未重布、未改原版、未降门槛、未关用户 EDA 窗口、未改安全策略、未关机；全部反例在临时副本上构造。

## 一、方法与结果

红队脚本 `probes/redteam.py` 构造 12 个**与前两轮完全不同**的新反例，逐个打三个门禁。
逐项判定与定性见 `probes/redteam-results.json`（每项带 `classification` 字段）。

| 门禁 | 新反例 | 修复前 | 修复后 | 定性 |
|---|---|---|---|---|
| Gerber | 焊盘 aperture 圆形 16→12（尺寸变） | 误通过 | `pad_aperture_mismatch` | 真漏洞，已修 |
| Gerber | 焊盘形状 14(矩)→16(圆) | 误通过 | `pad_aperture_mismatch` | 真漏洞，已修 |
| Gerber | 两焊盘坐标互换（孔径分配变） | 误通过（脚本 bug 掩盖） | `pad_aperture_mismatch` | 真漏洞，已修 |
| Gerber | 过孔 aperture 17→18 | 已检出 | `via_diameter_mismatch` | 已有覆盖，复验有效 |
| Gerber | 走线中段断开 | 已检出 | `track_segment_or_width_mismatch` | 已有覆盖，复验有效 |
| CLI | 声明的 summary 为 null | 误通过 | 拒绝：`summary is not an object` | 真漏洞，已修 |
| 泪滴 | 绑定记录后缀追加伪造 JSON | 已拒绝 | `unbound_record` | 已有覆盖，复验有效 |
| 泪滴 | UTC 用合法 Z 后缀 | 通过 | 通过 | 正向对照 |

## 二、修复内容

1. `tools/gerber_consistency.py`
   - `_apertures` 从"仅圆形直径"扩展为解析全部 C/O/R 形状的宽高；
   - `_flash_events` 返回 `(x, y, shape, w, h, ap)`，via/track 核对同步适配；
   - 新增 `_pad_spec`（原生 defaultPad → 期望 aperture 形状+尺寸）、`_match_pads`（坐标一对一匹配后再核形状+尺寸）；
   - pad 核对从"只比坐标"升级为"坐标 + 形状 + 双尺寸"，新增 `pad_aperture_mismatch` 失败项。
2. `tools/eda_cli.py`
   - `check`：当 `expect.fields` 声明了 `summary` 时，summary 必须是 dict，null 不再被当作"无 summary 可跳过"。
3. `tests/test_p03_gates.py`
   - 新增 3 项回归：`test_null_summary_rejected`、`test_pad_aperture_swap_rejected`、`test_pad_size_rejected`。

## 三、三个未拒绝项的定性（不是漏洞，勿误读）

红队脚本中有 3 项显示 FALSE_PASS，逐项核实后**均非工具漏洞**：

- `doctor_connected_false`：`doctor` 的职责是读回连接状态，`connected=false` 是本机合法结果；`check` 只验信封结构。测试样本语义标注错误。
- `envelope_suffix_injection`：`envelope_from` 取最后一行 JSON 是既有设计；末行 `ok=false` 时 `check` 仍会拒。非误放行。
- `input_path_other_file`：测试层级错误，路径核对在 `validate_source`（已有 `test_input_mismatch_rejected` 证明会拒），不在 `check`。

## 四、结构性残留（未修，需上游契约变更）

- `counts_collision_mutated_pcb`：改 PCB 中一条 LINE 的坐标（特征计数不变），旧首检信封可重新绑定到内容已变的 PCB。
  - 根因：首检信封 `value` 只有 `pcb_uuid`/`drc`/`rat`/`counts`/`rebuilt`/`ok`，**没有任何内容摘要字段**；聚合计数无法表达"内容变了但数量没变"。
  - 修复路径：需在上游 CLI 首检脚本产出的信封中加入被检查文件的 SHA-256，`bind_first_pass` 与 `validate_first_pass` 再核对该摘要。这属于上游脚本契约变更，超出本轮三个门禁工具的范围，**未擅自臆造方案**。
  - 影响：首检证据只在"聚合计数"层面绑定，非"内容"层面。在真实流程中，首检与重建应连续对同一份文件完成，不应中途改动内容。

## 五、验证结果

- P0.3 反例回归：**33 项全绿**（上轮 30 + 新增 3）。
- 全套单测：**221 项全绿**（上轮 218 + 新增 3）。
- 规则门禁 `check_pcb_rule_gate.py`、quality/electrical `--check`：全 PASS。
- 独立副本（仅仓库内容，无工作区 `runs/`）复跑 `tests.test_p03_gates`：**33/33 OK、0 ERROR**（`/e/Temp/BC-redteam-VE3BPr`）。

## 六、边界与下一步

- **这是自测，不是独立复核。** 不产生产业放行结论。
- 生产 HOLD、不排名、分差 null；CLI live 仍被 `WMIC.exe` 黑名单阻断（未重试未绕过）。
- 未验证项不变：V07 装配净空/物料、V09 PI/SI/EMC/thermal/FAB、共同制造条件、BLUE 近端回流场求解。
- 下一步：① 若恢复第二方（Codex 或用户另行指定），请对本轮两个修复做独立复核；② 若要彻底关闭 `counts_collision`，需变更上游首检脚本契约（加内容摘要）——留待下一阶段决策，不臆造。
- 本轮改动未提交未推送。
