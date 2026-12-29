# 批次 2 · 输入 ③ 正式请求作业单：贴片厂 / 钢网厂

**致**：贴片厂 / 钢网厂（责任方签署）
**目标判据**：`L2`（钢网开口与实物极性方向复核，`assembly_document`）、`U4b`（实物焊脚覆盖与焊端重叠量，`physical_sample`）、`S2`（1:1 贴装图与样件复核焊端重叠、按压空间及实际触点方向，`physical_sample`）
**契约**：`runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json`
**性质**：本单是外部输入请求，不是签署确认、样件验收或投产授权。设计侧复算与公开资料入口**不能**作为 `assembly_document` / `physical_sample` 类证据。

## 一、需交付原件（每项含版本号/日期/责任人）

1. **钢网开口图**：LED1 六垫及 SW1/SW2/USB1 对应开口的 Gerber 或 PDF，含开口尺寸、缩小/扩大比例与钢网厚度。当前 `cam.json` 无钢网层，设计侧无法推断。
2. **1:1 贴装图**：LED1、SW1、SW2、USB1 的贴装方向与极性标注，1:1 可打印比例尺。
3. **首件贴片极性照片**：≥2 视角，含参照物与刻度，能判读 LED1 公共阴极方向、SW 触点方向、USB1 焊端重叠。

## 二、需书面回答的问题

1. 钢网开口相对六垫的缩小比例与依据是什么？LED1 公共阴极（1–3 脚）在贴装图上的方向标注是否与实物首件一致？
2. USB1 焊脚与焊盘的覆盖/重叠量实测值是多少？相对设计侧 0.05 mm 节距差，是否判定可焊（给出判定依据与工艺窗口）？
3. SW1/SW2 的 1:1 贴装图上，按压空间与实际触点方向如何标注？与器件资料 C318884 第 1 页的 3.75 mm 行距是否一致？
4. 使用的阻焊/钢网能力版本号与日期是什么？（与输入 ② 板厂能力版本共同构成"共同制造条件"的输入。）

## 三、设计侧已知事实（仅供对照，不替代原件）

- 离线复算：LED1 `angle=180`、公共阴极 1–3 脚、22 处 Arial 丝印、无钢网层；USB1 槽心到板边 1.862 mm；SW 净距 7.0104 / 4.0386 mm。
- 上述数值来自当前 PCB 重算（`offline_recheck.json`），**不构成**实物贴装或钢网确认。

## 四、回填方式（责任方原件到位后由执行方操作）

1. 原件放 `runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/inbox/3/`。
2. 照 `inbox/ATTESTATION_GUIDE.md` 填 `attestation.json`：`original_file`、`signer`、`date`（YYYY-MM-DD）、`original_sha256`（64 位小写 hex，`sha256sum <原件>` 取得）。
3. `python -B apply_batch23.py` dry-run → `--apply`；脚本校验原件 SHA 与 attestation 后回填契约并重放 `check_preflight_closure.py`，门禁失败自动恢复契约原字节。
4. 高信任类 `blocked` 不得携带 attestation；不得代签、不得用 OCR/器件页/设计复算冒充书面确认。
