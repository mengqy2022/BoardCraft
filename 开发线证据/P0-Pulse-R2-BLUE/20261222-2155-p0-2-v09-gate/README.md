# P0-2 · V09 六类机器门禁与反例探针（2026-12-22 21:55）

正在使用 boardcraft-contest v1.0.0（方法论底座 boardcraft v3.0.2）；本次适用：核验与证据归档（evidence-loop）/ P0.4 证据硬化 P0-2。关闭自行复核发现 **P1-2「V09 六类无机器门禁、属自证」**，把六类审查的字段/证据/数值一致性变成一键可复放、可证伪的门禁。

## 交付物

| 路径 | 内容 |
|---|---|
| `contest/BoardCraft/tools/check_v09_review.py` | 新增门禁（纯标准库，不依赖 shapely/几何工具链） |
| `contest/BoardCraft/tests/test_check_v09_review.py` | 新增自包含合成夹具单测，纳入 `unittest discover` 回归入口 |
| `probe_negative.py` | 真实证据包上的 15 个反例 + 2 个正对照探针 |
| `negative_probes.json` | 探针机器可读结果 |
| `gate_result.json` | 门禁对真实证据包的 `--json-out` 结果 |

调用口径：

```
cd contest/BoardCraft
python -B tools/check_v09_review.py \
  ../../runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/evidence/engineering-review.json \
  --stage ../../runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/PCB_STAGE_FINAL.json \
  --json-out ../../runs/P0-Pulse-R2-BLUE/20261222-2155-p0-2-v09-gate/gate_result.json
```

## 门禁实际校验的 8 组判据

1. **信封绑定**：`schema=pcb-v09-six-categories-v1`、`revision`、`utc` ISO-8601、`scope` 必须含免责声明、`pcb_sha256` 64 位小写 hex。
2. **注册绑定**：被检查文件必须解析为阶段记录注册的 `engineering` artifact；`pcb` artifact 实际字节摘要必须等于 `review.pcb_sha256`，且 `geometry`/`copper` artifact 的 `pcb_sha256` 必须同值。
3. **artifact 新鲜度**：阶段记录 25 个 artifacts 逐个实测 SHA-256，过期即拒；`pcb`/`inventory`/`engineering`/`geometry`/`copper`/`gerber` 必需。
4. **六类完整字段**：`categories` 恰为 `electrical/PI/SI/EMC/THERMAL/FAB`；每类 8 个文本字段 + 3 个列表字段齐全且非空，列表不得重复，类 `revision` 必须含顶层 `revision`。
5. **证据键可解析**：每个 `evidence` 键必须落在已验证 artifacts 中，且不得少于 `pcb`/`inventory` 之外的独立证据；类 `evidence` 必须与其 `checks_keys` 对应 checks 的 evidence 有交集。
6. **checks 映射**：`checks_keys` 并集恰为 8 个必需键；被引用的 check 必须 `pass`，若为 `not_applicable` 必须有 rationale 与分类依据 evidence。
7. **数值可复算**（关键可证伪项）：从已验证 `geometry`/`copper`/`gerber`/`pin_check` artifact 重算 27 个锚点，要求各自出现在对应类的 `result`/`margin` 文本中（容差 0.0006）。含电源地铜路 235.208 mm、7 loops、117 paths、BLUE 14.142 / SWCLK 19.934 / SWDIO 15.806 / TEMP 18.357 / SCL 26.691 / SDA 28.932 mm、48 过孔、0 直角、地铜 1771.498 / 2208.52、工具净距 0.7797 mm、板边距 0.5588 mm、焊盘间隙 9.044 mil、55 泪滴、26 底层线段/48 闪光/48 钻孔、140 脚、22 网等。Gerber artifact 必须 `pass_gate=true` 且 `failures`/`pending` 空，FAB `result` 必须记 `pass_gate=true`。
8. **纪律与诚实性**：每类 `open_items` 非空且至少一条显式未关闭项；`acceptance`/`result`/`margin` 不得出现 `实测通过`/`仿真通过`/`合规通过` 等假通过措辞；THERMAL 的 `result`/`margin` 必须声明「估算」；阶段记录里所有 `not_applicable` checks 必须有 rationale 且 evidence 命中 `classification/design/equivalence/review_md/copper` 分类依据键。

门禁明确声明：**不跑 EDA、不测几何、不证明样机性能/仿真/合规**；只校验证据包自身的可复放一致性。

## 探针结果（真实证据包，逐字段内存变异、归档文件只读）

- baseline `validate(...)` → `[]`（PASS）
- **15/15 反例按预期拒绝**，2/2 正对照放行：缺类、缺必需字段、空 open_items、未知/重复证据键、BLUE 数值篡改 14.142→14.999、FAB 工具净距 0.7797→0.9999、假通过措辞、THERMAL 删「估算」、scope 去免责、schema 篡改、checks_keys 清空、na 无分类依据、check 未 pass、artifact SHA 过期。
- 面板中另含 1 个探针暴露的判定范围问题并已修复：原 THERMAL「估算」声明检查覆盖了 `acceptance`（验收准则里的"估算"也能满足），收紧为只查 `result`/`margin` 后该反例才被正确拒绝。

单测侧 `tests/test_check_v09_review.py` 用**仓库内自包含合成夹具**（不依赖 `runs/` 或几何工具链），含 3 个测试：干净包 PASS、16 个负例子测试（含"审查文件不是注册 artifact"）、PCB SHA 绑定改动/恢复。`unittest discover` 由 231 项增至 **234 项 OK**（66.424s）。

## 回归与门禁复验

| 项 | 结果 |
|---|---|
| `unittest discover -s tests -p "test_*.py"` | **234 tests OK** |
| `engineering/tools/check_pcb_rule_gate.py` | OK |
| `check_pcb_stage.py --stage final`（候选 26） | OK |
| `check_v09_review.py`（真实证据包） | OK，`gate_result.json status=PASS` |
| `quality.py --check` / `electrical.py --check` | 通过，veto []，production HOLD |

## 边界与下一步

- P1-2 关闭的是**机器门禁缺失**，不等于组织意义上的独立复核；Codex 复核缺位的三条替代方案仍待用户决策，本轮不代决。
- 门禁经 `unittest discover` 纳入回归入口；**没有改 `quality.py --check`**，因为那会把仓库外 `runs/` 证据路径硬编码进产品工具，且网关注册属于 P0-3 范围。
- 尚未改：`AGENTS.md` 规则路由、`check_pcb_rule_gate.py` 注册、`PCB_STAGE_FINAL.json` 的 artifacts 登记（v2 与本门禁结果）、`equivalence.json`/原版/候选 26/工具源码/全局 Skill/安全策略。本轮未调 EDA 写操作。
- 生产 HOLD、不排名、分差 null 不变；`pulse_preflight.py --r2 --require-ready` 仍返回 2、`production_release=false`（四组未关闭）；BLUE 近端回流场求解、实测/EMC 认证/热实测/DFM、共同制造条件、材料授权与 `SOURCES.md` 澄清、`ranking_blockers` 待处理。
- **未提交、未推送**，按约定等用户确认。下一步 **P0-3**：把 v2 与 V09 门禁注册进规则路由/规则门禁（缺项报错而非静默），并把 v2 登记进 artifacts。
