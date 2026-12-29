# 一键证据重放指南（给第二方 / 另一会话）

Codex 暂时无法接手时，用这份指南在**不依赖任何会话上下文、不打开嘉立创EDA**的前提下复放当前全部离线证据。第二方不需要信任生成脚本的作者，只需要重放并看退出码。

## 一条命令

在 `D:/workplace/workplace_Embedded` 下执行（**必须用带 shapely 的解释器**）：

```bash
"D:/software/FreeCAD 1.1/bin/python.exe" -B runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/replay_all.py
```

为什么是这个解释器：默认 `python` 3.13.14 无 shapely；`E:/Temp/BoardCraftGeometry` 是 `cp314` 扩展、ABI 不匹配（会报 7 个 loader ImportError + 2 个 FAIL，属环境问题非代码回归）。FreeCAD 自带 Python 3.11.14 + shapely 2.2.0，是 P0 离线复算的原环境。

退出 0 = `PASS_REPLAY_ONLY`；退出 1 = `FAIL`，并在终端逐条打印 `ERROR`。结果落 `replay_result.json`。

## 它复放什么

| 组 | 内容 | 期望 |
|---|---|---|
| artifact 新鲜度 | `PCB_STAGE_FINAL.json` 登记的 26 个 artifacts，逐项实测 SHA-256 | 全部 `ok` |
| 证据存在性 | 9 份关键证据（stage/review/pcb/contract/equivalence-v2/官方曲线/manifest/attestation 指南/preflight） | 全部存在并记录 SHA |
| 7 个门禁 | 规则门禁、V07 stage final、V09 六类门禁、preflight 契约门禁、`--r2 --require-ready`、quality `--check`、electrical `--check` | 前 4、后 2 退出 0；`--require-ready` **必须退出 2** |
| 生产 HOLD 断言 | `production_release`/`hardware_tested` 为 false、`status=needs_review`、`effective_uf` 全 null、契约 `status_counts` 6/2/8、`expected_exit_now=2` | 无 `hold_violation` |

## 反例探针（证明它不是自证）

```bash
"D:/software/FreeCAD 1.1/bin/python.exe" -B runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/probe_negative.py
```

在隔离临时夹具上构造 7 类篡改（artifact SHA 不符 / artifact 文件缺失 / 证据缺失 / 伪造 `production_release` / 伪造 `--require-ready` 退出 0 / 伪造全 closed / 伪造 `effective_uf`），均须被拒；另 3 项真实基线须放行。基线 10/10 PASS。全程只读真实工作区。

## 干净环境取回证据包（方案①的配套，2026-12-23 新增）

`replay_all.py` 与 7 个门禁会读取工作区里 `runs/`、`contest/BoardCraft/`、`engineering/` 下的文件；干净 clone / 另一台机器按下面三步变成可判定动作，而不是靠猜。

```bash
# 1. 生成清单（相对工作区根 + SHA-256，自动发现门禁依赖）
"D:/software/FreeCAD 1.1/bin/python.exe" -B runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/evidence_pack_manifest.py
# 2. 在目标环境按 evidence_pack_manifest.json 的 entries[].path 取回文件后校验
"D:/software/FreeCAD 1.1/bin/python.exe" -B runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/verify_evidence_pack.py --root <目标根> --self-test
# 3. 校验 PASS 后再跑一键复放
"D:/software/FreeCAD 1.1/bin/python.exe" -B runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/replay_all.py --root <目标根>
```

- 清单分组：`replay_pack` 8 / `gates` 7 / `gate_modules` 28（从门禁源码递归解析 import）/ `evidence` 9 / `rule_gate_deps` 15 / `contract_evidence` 33 / `check_data` 345 / `native_projects` 72 / `artifacts` 26，去重后 **469 个文件**。
- `verify_evidence_pack.py --self-test` **6/6**：真实根基线、骨架与清单 SHA 全一致、**隔离骨架跑 `replay_all.py` 得 `PASS_REPLAY_ONLY`**（这是清单完备性的机器判定，不是口头声明）、缺文件被拒、SHA 篡改被拒、无关文件不误伤。产物 `evidence_pack_probes.json`、`verification_result.json`。
- 清单是**当前工作区字节状态的快照**：任何证据更新后需重跑 `evidence_pack_manifest.py` 重新生成，否则 `verify` 会报 `sha_mismatch`（预期行为，不是 bug）。
- 完备性边界：清单覆盖 7 门禁在隔离骨架上实际读取的全部文件（由 `skeleton_replay_pass` 证明），**不声称覆盖未来新增门禁**；新增门禁后 `--self-test` 会检出缺口。

## 下一阶段就绪判定（只读）

`python -B runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/p1_readiness.py [--out p1_readiness.json] [--self-test]`：只读枚举 16 项契约、5 个 inbox 槽位、`--require-ready` 退出码、B 组对照实验与独立复核决策、P1-2 阶段 A 的 A1/A3 状态，按「Codex 专属 / 非 Codex 硬阻断」分组输出 `BLOCKED` 或 `READY_FOR_P1` 及缺口清单。`--self-test` 6/6 探针（含伪造明示接受不得解锁）。该脚本不修改任何证据或生产状态，结论仅为现状判定，不代用户决策。

## 边界（必须随重放结论一起读）

- 这是**只读重放离线门禁、文件新鲜度与生产 HOLD 断言**，不跑 EDA、不测几何、不证明样机性能/仿真/合规。
- `PASS_REPLAY_ONLY` **不等于组织意义上的独立复核**，也不改变 ROADMAP「独立复核替代方案留给用户决策、不代决」的口径。用户/第三方若明示接受「机器门禁 + 可重放证据」替代，需把决定写入 `HANDOFF.md` 与 `SOURCES.md`，本包不代决。
- 不改变生产状态：生产 HOLD、不排名、分差 null、preflight 四组未关闭。重放通过不代表可以进 P1 功能开发。
- 门禁本身的静态注册检查引用本机 `runs/` 与 `contest/BoardCraft/` 证据，干净 clone 需先取回证据包（缺项报错是预期行为）。
