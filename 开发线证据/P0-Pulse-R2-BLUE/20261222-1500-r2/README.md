# P0.3-Pulse-R2-BLUE · WorkBuddy 第二轮修复（回应 Codex 14:41 独立复核）

本目录是 Codex 退回后的修复与回交入口。原版、候选 26、上一轮运行目录与用户 EDA 窗口均未改动；未重布、未改门槛、未改安全策略、未执行关机。

## 1. Codex 退回项

Codex 复核输入：`runs/P0-Pulse-R2-BLUE/codex-p03-review-20261222-1441/adversarial-checks.json`、`inputs.json`、`standalone-p03.log`、`workspace-tests.log`。

两类问题：

1. **九类误放行**（上一轮 21 项反例未覆盖）：
   - 泪滴：A 原始首检被重新绑定成 B（`counts.lines=200` vs 实际 199）、负飞线计数、非法 UTC、内层 UUID 错误，均仍生成 5 个泪滴。
   - Gerber：删一个焊盘闪光、多一条走线、删一个铜区、缺钻孔文件，均仍 `pass_gate=true`。
   - CLI：回复缺 `input.path` 仍通过格式门禁。
2. **测试不可移植**：上一轮 21 项测试依赖工作区根目录 `runs/...` 证据；Codex 在独立副本 `E:\Temp\BC-standalone-cjgcn2yr` 跑时 14 项 `FileNotFoundError` ERROR，仅 CLI 7 项通过。

## 2. 修复

| 门禁 | 文件 | 修复要点 |
|---|---|---|
| 泪滴 | `tools/blue_teardrop_rebuild.py` | 新增 `_counts()` / `_verify_envelope()` / `_verify_utc()`。`bind` 与 `validate` 双向核对：信封内 `pcb_uuid` 与 `counts.(lines,vias,pours,pads)` 必须等于当前 PCB 原生统计（pads=PAD_NET+PAD）；UTC 必须是合法带时区 ISO-8601 且不在未来；飞线计数器必须为非负整数。`rat.total` 只在严格 `>0` 时判 FAIL，负数改判 BLOCKED。 |
| Gerber | `tools/gerber_consistency.py` | 缺钻孔文件改判失败（同时保留 pending 说明）；Pad 段按底层 16 个 SMD 焊盘 + 4 个安装孔共 20 个坐标双向核对；Track 双向核对（原生线→Gerber 与 Gerber 段→原生线，含宽度）；Copper 段 region 数=底层 POUR 数、TearDrop 段 region 数=底层 TEARDROP 数（8），删任一 region 即失败。 |
| CLI | `tools/eda_cli.py` | `FORMAT_EXPECT` 增加 `input` 必填；`validate_source` 要求 `input.path` 为非空字符串且解析后与目标文件一致，缺字段不再跳过。 |

## 3. 验证证据

- `probes/reproduce.py`：同一脚本对当前工具跑全部 14 类反例（9 类新 + 3 类旧 + 2 类干净对照）。
- `probes/before.json`：修复前误放行基线，与 Codex `adversarial-checks.json` 一致。
- `probes/after.json`：修复后判定——9 类新反例全部拒绝，干净泪滴仍生成 5 个、干净 GBL 仍 `pass_gate=true`。
- `probes/mid.json`：中间态（泪滴已修、Gerber 未修）留档，非最终判定。
- `tests/test_p03_gates.py`：由 21 项扩到 **30 项**，新增 Codex 9 类反例回归；证据样本复制到仓库内 `tests/fixtures/p03/`（8 个文件，约 3.3 MB），脱离工作区 `runs/` 依赖。
- 独立副本复跑：`/e/Temp/BC-standalone-HPehPg/contest/BoardCraft`（仅仓库内容，无工作区 `runs/`）跑 `tests.test_p03_gates` → **30 tests, OK, 0 ERROR**。
- 全套回归：218 项单测 OK；规则门禁 OK；`quality.py --check` 与 `electrical.py --check` OK（均 HOLD）。
- 原 CLI 测试夹具 `tests/test_eda_cli.py` 补 `input.path`，语义不变（warning 拒绝仍生效）。

## 4. 未验证项与边界

- 本机 `--live` 仍 BLOCKED：`WMIC.exe` 在宿主 Program Blacklist，`open --headless` exit 3。按约束未重试、未绕过。Codex 端 09:52 真实 CLI 证据仍为 `runs/P0-Pulse-R2-BLUE/p03-cli-20261222T015151428691Z/`。
- V07 装配净空/物料依据、V09 的 PI/SI/EMC/thermal/FAB 仍 pending；共同制造条件未确认；BLUE 近端回流与 EMC 未做场求解。
- 生产 HOLD，不排名、不放行。本轮只修验收判据与测试可移植性，未改候选、未改板、未降门槛。
- 内层仓库改动未提交、未推送；外层 HANDOFF 与日志同步追加。

## 5. 下一步

交回 Codex 独立复核：请按 `codex-p03-review-20261222-1441` 的同一组对抗样本重跑，并再次在独立副本复跑 `tests.test_p03_gates` 确认零 ERROR。若通过，再决定 P0.3 关闭与后续 P1；如需关闭 live 阻断，须由用户自行放宽本机 WMIC 黑名单后重跑 A/B 终检。
