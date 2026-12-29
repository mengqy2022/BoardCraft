# U1 / U2 attestation 填写指南（照着填即可）

**用途**：批次 1 的 `U1`、`U2` 属 `supplier_confirmation` 高信任类，关闭判据必须有责任方**签署原件** + 本目录下的 `attestation.json`。本指南给出模板、字段口径、SHA 求法与一键验真命令。执行方不得代签，也不得用 OCR、公开器件页或设计复算冒充书面确认。

## 槽位与判据映射

| 判据 | 输入 | 责任方 | 原件与模板目录 |
| --- | --- | --- | --- |
| `U1`（partial，`supplier_confirmation`） | ① | 连接器供应商 / 厂家 AE（TYPE-C-31-M-17 / 韩荣 HRO） | `inbox/U1/` |
| `U2`（blocked，`supplier_confirmation`） | ② | PCB 板厂 | `inbox/U2/` |

`inbox/U1/attestation.template.json`、`inbox/U2/attestation.template.json` 是**模板**，脚本只认同名目录下的 `attestation.json`；模板本身不会被读取，也不会触发关闭。

## 填写 4 步

**第 1 步 · 放原件**
把责任方书面回复（邮件导出/盖章函）或带版本号、生效日期的图纸/工艺能力规范 PDF 放进对应目录。内容要求见 `requests/U1_supplier_confirmation.md`（4 问：2.60±0.1 基线定义、相关尺寸释义、推荐插合与配合尺寸、槽孔与焊脚）与 `requests/U2_pcb_fab_confirmation.md`（4 问：镀后成品槽宽公差、换算与检验口径、能力版本、可制造性意见）。

**第 2 步 · 求原件 SHA-256**（Git Bash，工作目录为工作区根 `D:/workplace/workplace_Embedded`）
```bash
sha256sum "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/inbox/U1/<原件文件名>"
sha256sum "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/inbox/U2/<原件文件名>"
```
取输出**第一列**（64 位小写 hex）。也可用 Python：
```bash
python -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" "<原件路径>"
```

**第 3 步 · 复制模板并填 4 个字段**
```bash
cp "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/inbox/U1/attestation.template.json" \
   "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/inbox/U1/attestation.json"
cp "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/inbox/U2/attestation.template.json" \
   "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/inbox/U2/attestation.json"
```
把 4 个 `<填：…>` 占位符全部替换成真实值，**不要保留尖括号、不要加字段、不要加注释**（JSON 不支持注释）。

**第 4 步 · 验真与回填**
```bash
python -B runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/apply_batch1.py            # dry-run，先看 can_close
python -B runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/apply_batch1.py --apply   # 确认后才回填
```
`--apply` 只回填通过校验的判据，更新 `status_counts`/`expected_exit_now`，然后重放 `check_preflight_closure.py`；门禁失败会**恢复契约原字节**。

## 字段校验规则（与 `apply_batch1.py::validate_inbox` 一致）

| 字段 | 规则 |
| --- | --- |
| `original_file` | 非空；必须是**本目录下**的真实文件名（含扩展名），`Path(inbox/<slot>) / original_file` 能解析到文件；不写绝对路径、不写子目录 |
| `signer` | 非空；责任方签署方（厂家 AE / 供应商 / 板厂部门 + 签署人） |
| `date` | 严格 `YYYY-MM-DD`（正则 `\d{4}-\d{2}-\d{2}`） |
| `original_sha256` | 严格 `^[0-9a-f]{64}$`（64 位**小写** hex），且必须等于原件的实测 SHA-256 |

回填进契约的 evidence 为 `{path, sha256, source, supports, cannot_prove, attestation{signer,date,original_sha256}}`；`original_file` 只用于定位原件，不写入契约。门禁 `check_preflight_closure.py` 要求高信任类 `closed` 时 evidence 带完整 attestation，且 `blocked` 状态不得携带 attestation。

## 常见报错对照

| dry-run 的 `reason` | 原因 / 处理 |
| --- | --- |
| `inbox/U1/attestation.json missing` | 文件必须叫 `attestation.json`（模板名 `attestation.template.json` 不算） |
| `attestation unreadable: ...` | JSON 语法错误（多余逗号、注释、尖括号未加引号） |
| `signer missing` / `date missing or not YYYY-MM-DD` | 字段未填或日期格式不对（如 `2026/12/23`） |
| `original_sha256 missing or not 64 lowercase hex` | 占位符没换、用了大写 hex、带空格或长度不对 |
| `original_file missing on disk` | 原件未放进同目录，或文件名与 `original_file` 不一致 |
| `original SHA mismatch: disk ... vs attestation ...` | 原件在算 SHA 之后被改动过；重跑第 2 步并同步更新字段 |

## 填写示例（**格式参考，切勿直接使用**）

```json
{
  "original_file": "U1_HRO_TYPE-C-31-M-17_确认函_20261223.pdf",
  "signer": "韩国韩荣 HRO 厂家 AE / 张三",
  "date": "2026-12-23",
  "original_sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
}
```
示例中的 SHA 是占位值；必须用 `sha256sum` 实测值替换，否则 `original SHA mismatch` 会被拒绝。

## 铁律

- 不得由执行方代签、不得构造不存在的 `signer` / `date` / `original_sha256`。
- 不得用 OCR 文本、公开器件页、Samsung 官方曲线或设计侧复算冒充 `supplier_confirmation`。
- 不得把 `status=partial` 直接写 `closed` 以降低阻塞数；不得在 `blocked` 状态提前挂 attestation。
- 单份原件只关闭对应判据，**不等于**样件实测、贴装首件或电气测量；不释放生产，不得据此填 `preflight.json` 的 `effective_uf` 或改 `production_release` / `hardware_tested`。

## 本轮口径修正（留证）

`apply_batch1.py` 原 `candidates = {"U1": "1", "U2": "2"}` 按**输入 id**查 `inbox/1/`、`inbox/2/`，与 `batch1_inputs_manifest.json` 的 `inbox_path`、两份 `requests/*.md`、`README.md`、`HANDOFF.md` 全部写明的 `inbox/U1/`、`inbox/U2/` 不一致——照文档放原件永远不会被读到。本轮改为按**判据 id** `{"U1": "U1", "U2": "U2"}` 并与文档口径统一；改前脚本快照 `probes/apply_batch1_before_inbox_fix.py.bak`（SHA `ef9df5a7…`），改后 SHA `356a23f4…`。`--apply` 的校验、回填、门禁重放与失败回滚逻辑**未改**，契约与 `preflight.json` 未改。
