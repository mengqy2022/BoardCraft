# 可直接发给新会话的消息（方案①·另一会话重放探针）

> 下面代码块整段复制即可。新会话没有任何上下文，所以消息里自带路径、命令、判据、回填格式与禁止项。

```
你是独立复放方，只按命令与退出码判断，不要信任任何口头结论。这是只读复放任务，不改任何设计或生产状态。

【工作目录与前置】
工作目录 D:/workplace/workplace_Embedded。先读：
- runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/REPLAY_GUIDE.md
- 同目录 README.md 与 SECOND_SESSION_REQUEST.md
- 工作区根 HANDOFF.md 的 09:16、09:31、09:40 三节
解释器固定用 "D:/software/FreeCAD 1.1/bin/python.exe"（Python 3.11.14 + shapely 2.2.0）。默认 python 3.13.14 无 shapely，E:/Temp/BoardCraftGeometry 是 cp314 扩展、ABI 不匹配，别用。

【执行这四条命令，逐条记录退出码】
1) -B runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/replay_all.py
2) -B runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/probe_negative.py
3) -B contest/BoardCraft/tools/pulse_preflight.py --r2 --require-ready
4) -B runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.py --self-test

【验收判据，逐条给 PASS/FAIL】
- 命令1：退出 0、verdict=PASS_REPLAY_ONLY、26 artifacts 新鲜度全 ok、9 证据齐、errors=[]。
- 7 个门禁：规则门禁 / V07 stage final / V09 六类 / preflight closure / quality --check / electrical --check 退出 0；--r2 --require-ready 必须退出 2（退出 0 是异常，不是通过）。
- 生产 HOLD 断言：production_release=false、hardware_tested=false、status=needs_review、effective_uf 全 null、契约 status_counts=6/2/8；replay_result.json 的 hold.require_ready_exit=2（注：契约本身无 expected_exit_now 字段）。
- 命令2：反例探针 10/10 PASS（3 正对照 + 7 类篡改被拒）。
- 命令4：退出 0、探针 6/6、pcb_sha256=0343af426f904608dfe89237bf2e5e55cf64f45fbb28be10b7ca43bf26b0cf26 五方一致。
- 文件状态：除以下 5 个结果文件被重写外，任何证据、契约、源码、PCB 字节都不得变化（可用 git status 与 SHA 抽查确认）：replay_result.json、20261222-2335-replay-pack/negative_probes.json、second_session_result.json、20261223-0920-p1-2-stage-a/stage_a_geometry.json、20261223-0920-p1-2-stage-a/negative_probes.json。

【回填】
把结论写到 runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/second_session_result.json，字段：
schema="second-session-replay-result-v1"、utc、session_identity（如实写会话/宿主标识，不冒称第三方）、python="3.11.14"、commands（四条）、replay_verdict、replay_exit、gates（7 项退出码）、hold、negative_probes、stage_a_probes、files_modified、declared_not、verdict。
declared_not 必须含：organizationally independent review / prototype measurement / simulation / field solve / production release。
verdict 只能是 PASS_REPLAY_ONLY 或 FAIL；FAIL 时逐条列出 ERROR，不要自行修复后重报通过。

【禁止】
不得修改证据、契约、preflight.json、生产状态字段或门禁源码；不得代签 attestation、不得填 effective_uf、不得改 production_release/hardware_tested；不得把本次复放说成组织意义独立复核、样机实测、仿真或场求解；不得因复放通过就宣称可以进入 P1 功能开发、排名或分差计算。

【回复格式】
先一句话给结论（PASS_REPLAY_ONLY / FAIL），再给四条命令退出码、7 门禁表、探针数、HOLD 断言结果、文件改动清单、回填文件路径；有 ERROR 就逐条列。
```

## 发之前你要知道的两件事

1. 这段消息执行的是**方案①：另一会话只读机器复放**，产出是"证据未漂移、门禁可复放、无伪造状态"的实证。**不构成组织意义上的独立复核**，也不解除任何门禁：生产 HOLD、不排名、分差 null、preflight 四组未关闭、`--require-ready` 退出 2 都不会变。
2. 新会话回填的 `second_session_result.json` 是这次复放的留证；之后仍按 HANDOFF 09:31 顺序推进（责任方原件 → 契约全 closed → P1-2 阶段 B/C）。若评审方日后明确要求组织意义独立复核，再走方案②第三方只读签署，或在证据齐全后由用户明示走方案③。
