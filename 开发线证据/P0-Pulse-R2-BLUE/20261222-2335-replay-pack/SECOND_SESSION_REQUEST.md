# 方案①·另一会话重放探针 作业单（给第二方 / 新会话）

**定位**：2026-12-23 09:40 从三个「独立复核替代方案」中选定 **① 另一会话重放探针**。选它不是因为它等价于独立复核，而是因为它**零口径让步、零不可逆变更、立刻可执行**。
**必须随结论一起声明**：这是**另一会话的只读机器复放证据**，执行主体仍属同一账号/模型体系，**不构成组织意义上的独立复核**；不改变 ROADMAP「独立复核替代方案留给用户决策、不代决」的口径，也不关闭任何判据。

## 给新会话的可复制提示词

```
你是独立复放方。不要信任本会话之外的任何口头结论，只按下面的命令与退出码判断。

1. 工作目录 D:/workplace/workplace_Embedded；先读
   runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/REPLAY_GUIDE.md
   与同目录 README.md，再读根 HANDOFF.md 的 09:16 与 09:31 两节。
2. 用且仅用带 shapely 的解释器
   "D:/software/FreeCAD 1.1/bin/python.exe"（Python 3.11.14 + shapely 2.2.0）
   执行：
   -B runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/replay_all.py
   记录退出码与 replay_result.json 的 verdict。
3. 再执行反例探针：
   -B runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/probe_negative.py
   记录 passed/total 与 verdict。
4. 单独确认生产门禁：
   -B contest/BoardCraft/tools/pulse_preflight.py --r2 --require-ready
   期望退出码 2（不是 0）。
5. 复放阶段 A 几何基线（可选但建议）：
   -B runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.py --self-test
   期望退出 0、探针 6/6。
6. 把结论回填到本目录下的 second_session_result.json（字段见下方模板），
   并写明本次复放的时间、解释器版本、是否改动任何文件。

禁止：不得修改任何证据、契约、preflight.json、生产状态字段或门禁源码；
不得代签 attestation、不得填 effective_uf、不得改 production_release/hardware_tested；
不得把本次复放说成组织意义独立复核、样机实测、仿真或场求解；
不得因复放通过而宣称可以进入 P1 功能开发/排名/分差计算。
```

## 可判定验收判据

| 项 | 期望 |
|---|---|
| `replay_all.py` | 退出 **0**、`PASS_REPLAY_ONLY`、26 artifacts / 9 证据 / 7 门禁全对、`errors: []` |
| 7 个门禁 | 规则 / V07 / V09 / closure / quality / electrical 退出 0；`--require-ready` **必须退出 2** |
| 生产 HOLD 断言 | `production_release=false`、`hardware_tested=false`、`status=needs_review`、`effective_uf` 全 null、契约 6/2/8、`expected_exit_now=2` |
| `probe_negative.py` | **10/10 PASS**（3 正对照 + 7 类篡改被拒） |
| 阶段 A 基线 | 退出 0、探针 6/6、`pcb_sha256=0343af426f…` 五方一致 |
| 文件状态 | 除 `replay_result.json` 与 `second_session_result.json` 被重写外，**无任何证据/契约/源码字节变化** |

## 回填模板（`second_session_result.json`）

```json
{
  "schema": "second-session-replay-result-v1",
  "utc": "<ISO8601>",
  "session_identity": "<填：会话/宿主标识，如实写，不冒称第三方>",
  "python": "3.11.14",
  "commands": ["replay_all.py", "probe_negative.py", "pulse_preflight.py --r2 --require-ready", "stage_a_geometry.py --self-test"],
  "replay_verdict": "PASS_REPLAY_ONLY",
  "replay_exit": 0,
  "gates": "<填：7 项退出码，require_ready 必须为 2>",
  "hold": "OK",
  "negative_probes": "10/10",
  "stage_a_probes": "6/6",
  "files_modified": ["replay_result.json", "second_session_result.json"],
  "declared_not": ["organizationally independent review", "prototype measurement", "simulation", "field solve", "production release"],
  "verdict": "<填：PASS_REPLAY_ONLY 或 FAIL，FAIL 时逐条列 ERROR>"
}
```

## 为什么选①（选型留痕，便于接手方复核）

| 方案 | 独立性 | 成本 | 可逆性 | 当前判断 |
|---|---|---|---|---|
| **① 另一会话重放探针** | 会话隔离，**非**组织意义独立 | 一条命令、几十秒 | **只读、完全可逆** | **选定**：不做口径让步，产出正好是③将来若要做时的实证输入 |
| ② 第三方只读签署 | 真跨主体，唯一满足组织独立 | 最高（需第三方/Codex，当前都不可用） | 可逆但会长期阻塞 | 保留为**最终选项**，当前不现实 |
| ③ 明示接受机器门禁替代 | 口径让步（把独立复核降为机器门禁） | 低 | **不可逆**：需写入 HANDOFF 与 `docs/SOURCES.md`，公开仓库对外口径，改回留痕 | **现在不碰**：`SOURCES.md` 材料归属授权澄清本身未解除，四组未关闭、证据未齐全时提前认输，且**并不解锁 P1** |

一句话：③ 是"没有回滚方案的部署"，① 是"先让它正确跑起来"。评审方若日后明确要求组织意义独立复核，再走 ② 或在证据齐全后由用户明示走 ③。

## 边界

- 不写 `docs/SOURCES.md`、不改 ROADMAP 的「不代决」口径、不把 HANDOFF 的「留给决策」改成「已决定」。
- 不关闭 preflight 任何判据、不解除材料授权与共同制造条件、不进 P1-3；生产 HOLD、不排名、分差 null 不变。
- 本作业单只是把方案①变成可直接发出、可判定验收、可回填留证的动作，**不等于已完成复放**。
