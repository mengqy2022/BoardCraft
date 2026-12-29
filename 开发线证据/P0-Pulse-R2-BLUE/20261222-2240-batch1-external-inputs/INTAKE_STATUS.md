# 责任方原件入槽位 · 现状与作业单入口（2026-12-23 13:13 复验）

## 一句话结论

**槽位与校验管道全部就绪，但原件尚未到位，且执行方不得代签。** 当前 5 个槽位机器判定全是
`EMPTY_ORIGINAL`（只有 `attestation.template.json`），两个 dry-run 全是 `can_close=false`，
唯一缺口均为 `inbox/<slot>/attestation.json missing`。契约 `preflight_closure.json`
SHA 仍为 `bb922d51…`，未改。

13:13 用户确认「先按责任方原件走，dry-run 后人工确认 `--apply`」：只读一键管道
`intake_pipeline.py`（4/4 探针）判定 `WAITING_EXTERNAL_ORIGINALS`；**未执行任何 `--apply`、
未构造 attestation、未刷新 binding**。方案③（接受机器门禁替代组织独立复核）已定案，
但只解除复核主体独立性，不替代这 6 类责任方原件。

「把责任方原件入槽位」是**外部主体动作**：原件是 6 类责任方产生的签署文件
（供应商书面回复 / 板厂盖章能力规范 / 钢网图与首件照片 / 样件与 1:1 贴装图 / 样机实测记录）。
执行方手里没有，`ATTESTATION_GUIDE.md` 铁律与契约 4 条禁止捷径写死
「不得由执行方代签、不得构造 signer / date / original_sha256」，
也不得用 OCR、公开器件页或设计复算冒充 `supplier_confirmation`。**硬塞一个进去就是伪造。**

## 本轮复放结果（10:12，只读）

| 检查 | 结果 |
| --- | --- |
| `replay_all.py` | `PASS_REPLAY_ONLY`：26 artifacts / 9 证据 / 7 门禁 / hold=OK，退出 0 |
| `--r2 --require-ready` | **退出 2**（正常，退出 0 才是异常） |
| `apply_batch1.py` dry-run | `{'U1': False, 'U2': False, 'C1b': False}`；C1b 还需 `--accept-c1b` 明示口径决策 |
| `apply_batch23.py` dry-run | `{'3': False, '4': False, '5': False}` |
| `intake_precheck.py` | `{'EMPTY_ORIGINAL': 5}`；`--self-test` **6/6 PASS** |
| 桌面 / 下载只读扫描 | 无与 6 份请求作业单匹配的疑似原件（未移动任何文件） |

契约状态仍 `6/2/8`：U1 `partial`、U2 `blocked`、C1b `partial`，U3/U4b/L2/L3/S2/C1c/C1d 等 `blocked`。

## 5 个槽位速查

| 槽位 | 判据 | 责任方 | 证据类型 | 请求作业单 |
| --- | --- | --- | --- | --- |
| `U1` | U1 | 连接器供应商 / 厂家 AE（TYPE-C-31-M-17 / 韩荣 HRO） | `supplier_confirmation` | `requests/U1_supplier_confirmation.md` |
| `U2` | U2 | PCB 板厂 | `supplier_confirmation` | `requests/U2_pcb_fab_confirmation.md` |
| `3` | L2 | 贴片厂 / 钢网厂 | `assembly_document` | `20261222-2340-batch23-inputs/requests/B2_3_stencil_assembly.md` |
| `4` | U3 / U4b / S2 | 样件装配 / 结构 | `physical_sample` | `.../requests/B2_4_sample_mechanical.md` |
| `5` | L3 / C1c / C1d | 样机实测 | `measurement` | `.../requests/B3_5_prototype_measurement.md` |

`C1b` 不走 inbox（`attestation_required=false`）：需器件厂家逐点 DCBias/TCC 与老化系列，
以及 `--accept-c1b` 明示口径决策；族级典型数据口径需厂家澄清，严格口径未降。

## 原件到位后的流程（人工确认，脚本不代签）

一键只读判定（预检 + 两批 dry-run + binding 状态 + 打印下一步命令，不执行 `--apply`）：

```bash
PY="D:/software/FreeCAD 1.1/bin/python.exe"
B="runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs"
B23="runs/P0-Pulse-R2-BLUE/20261222-2340-batch23-inputs"

"$PY" -B "$B/intake_pipeline.py" --self-test   # 4/4 探针
"$PY" -B "$B/intake_pipeline.py"               # 只读判定，输出 intake_pipeline.json
```

分步命令（与 `intake_pipeline.py` 打印的完全一致）：

```bash
# 0) 责任方原件 + 签署 attestation 入槽（外部动作，执行方不得代签）

# 1) 预检：列出原件 SHA、校验 attestation 4 字段，四态判定
"$PY" -B "$B/intake_precheck.py"          # 目标：对应槽位 READY_FOR_DRY_RUN
"$PY" -B "$B/intake_precheck.py" --self-test

# 2) dry-run：权威判定 can_close（预检 READY 不等于可 --apply）
"$PY" -B "$B/apply_batch1.py" [--accept-c1b]
"$PY" -B "$B23/apply_batch23.py"

# 3) 人工核对 dry-run 全部 can_close=true 后才回填；门禁失败自动恢复契约原字节
"$PY" -B "$B/apply_batch1.py" [--accept-c1b] --apply

# 4) 顺序 --apply 时须刷新 batch23 的 manifest binding（dryrun_proof.py 已实测 stale 拒写）
#    令 "$B23/batch23_inputs_manifest.json" 的 binding.closure_contract.sha256 = 新契约 SHA，然后：
"$PY" -B "$B23/apply_batch23.py"
"$PY" -B "$B23/apply_batch23.py" --apply

# 5) 复放门禁
"$PY" -B runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/replay_all.py
```

`--accept-c1b` 是用户明示的族级口径决策，不是证据生成；用户 22:56 已定 C1b 严格口径，
不擅自加该参数。两批顺序 `--apply` 间的 binding 刷新是设计上的绑定要求，不是管道缺陷，
须由提交人在核对新契约 SHA 后执行，`intake_pipeline.py` 本身**只报不写**。

填 attestation 的 4 步（放原件 → `sha256sum` 求 64 位小写 hex → 复制模板填
`original_file` / `signer` / `date` / `original_sha256` → 验真）见 `inbox/ATTESTATION_GUIDE.md`。
隔离副本端到端演练 `dryrun_proof.py` **7/7 PASS**（真实工作区 6 项全 false、沙箱合规输入 6 项全 true、`--apply` 门禁 OK、顺序 `--apply` 的 `manifest binding stale` 已实测、演练前后真实工作区契约/槽位/已跟踪改动清单逐行一致）；本轮将其 `real_workspace_untouched` 的「已跟踪改动为 0」隐含前提校正为「演练前后清单一致」，检出能力不降。

预检器在 `validate_inbox` 规则上**额外加严**一项：任何字段残留 `<填：…>` 或尖括号占位符一律拒绝
（原 `validate_inbox` 对 `signer` 只判非空，模板值会被放行）。此为加严非放宽；
`READY_FOR_DRY_RUN` 仅表示可跑 dry-run，权威判定以 dry-run / 门禁为准。

## 四态与边界

`EMPTY_ORIGINAL` → `ATTESTATION_MISSING` → `ATTESTATION_INVALID` / `READY_FOR_DRY_RUN`。

- 预检器纯只读：不写 `attestation.json`、不生成签署草稿、不改契约与生产状态、不代签。
- 单份原件只关闭对应判据，**不等于**样件实测、贴装首件或电气测量；不释放生产。
- 生产 HOLD、不排名、分差 null、`ranking_blockers` 非空、`--require-ready` 退出 2 均不变；
  16 项全 closed 之前不进 P1-3、不算分差、不放行生产。
- 本轮未改产品工具/测试源码、契约、`preflight.json`、`effective_uf`、候选 26 正式字节、
  全局 Skill、安全策略；未调 EDA 写操作、未构造 attestation。
