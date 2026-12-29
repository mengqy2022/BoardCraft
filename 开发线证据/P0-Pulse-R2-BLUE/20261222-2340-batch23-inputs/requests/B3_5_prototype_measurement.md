# 批次 3 · 输入 ⑤ 正式请求作业单：样机实测

**致**：样机实测（责任方签署）
**目标判据**：`L3`（3.3 V / 560 Ω 条件下三色电流与可辨识性，`measurement`）、`C1c`（验证最差工况有效容量 ≥1 µF，`measurement`）、`C1d`（启动与负载阶跃验证，`measurement`）
**契约**：`runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json`
**性质**：本单是外部输入请求，不是实测数据或投产授权。设计侧估算与官方族级典型曲线**不能**作为 `measurement` 类证据，也不得用于填 `preflight.json` 的 `effective_uf`。

## 一、需交付原件（含仪表型号、量程、环境条件、原始数据）

1. **三色电流与可辨识性实测**：3.3 V / 560 Ω 条件下 RGB 三色电流、亮度主观/客观判据与可辨识性记录，附仪表型号、量程、环境照度与照片。
2. **最差工况有效容量测量**：C1（`CL21A475KAQNNNE`，5.25 V 偏压）与 C3（`CL21A106KAYNNNE`，3.37 V 偏压）在温度上限与老化条件下的有效容量，含测量方法（LCR / 容量-电压法）、条件、三次读数与 ≥1 µF 预算判定。
3. **启动与负载阶跃波形**：示波器截图 + 原始数据 CSV，含探头/带宽/触发设置、3V3 上电峰值与负载阶跃跌落。

## 二、需书面回答的问题

1. 三色电流实测值与设计侧 6.1 mA 估算的偏差是多少？在该照度下是否可辨识？
2. 最差工况有效容量是否满足 ≥1 µF 预算（C1 保持率 23.64%、C3 11.11%）？给出实测值而非插算值。
3. 启动与负载阶跃是否有超调/跌落/振荡超出器件与稳压器允许范围？

## 三、设计侧已知事实（仅供对照，不替代实测）

- 离线复算：C1 4.23 µF / 23.64%、C3 9.00 µF / 11.11%；`effective_uf` 保持 `null`。
- 官方族级逐点曲线（Samsung weblib，`c1b_official_curves.json`）：`CL21A475KAQNNNE` 族 111 点 DCBias，5.25 V 插算约 -33.96%；`CL21A106KAYNNNE` 族 121 点，3.37 V 约 -31.40%；条件 1 kHz / 1 Vrms / 25 °C。
- 该数据是**族级典型、仅供设计参考、可变更**，且缺独立老化逐点系列与精确封装码归属确认；C1b 按用户 22:56 决策保持严格口径（partial）。插算值**不得**填入 `effective_uf`，**不得**据此关闭 `C1c`。

## 四、回填方式

1. 原件放 `runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/inbox/5/`。
2. 照 `inbox/ATTESTATION_GUIDE.md` 填 `attestation.json`（`original_file` / `signer` / `date` / `original_sha256`）。
3. `python -B apply_batch23.py` dry-run → `--apply`；脚本只回填契约证据与判据状态，**不改 `preflight.json`、不填 `effective_uf`、不置生产状态**。
4. 全部 16 项 closed 后，才由提交人正式改写 `preflight.json` 并复放 `--r2 --require-ready` 至退出 0；证据齐全前不排名、不计算分差、不放行生产。
