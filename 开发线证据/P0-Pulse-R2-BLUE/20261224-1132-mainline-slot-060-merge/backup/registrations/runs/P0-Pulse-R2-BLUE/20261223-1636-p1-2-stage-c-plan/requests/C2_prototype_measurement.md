# 阶段 C-2 作业单模板：BLUE 样机实测

> **TEMPLATE_NOT_ORIGINAL_NOT_ATTESTATION**：本文件是空白请求模板，**不是**实测记录、原始数据或签署 attestation；不得计入契约证据或 attestation 槽位。

**致**：样机实测（责任方签署）
**绑定 PCB SHA-256**：`0343af426f904608dfe89237bf2e5e55cf64f45fbb28be10b7ca43bf26b0cf26`
**A3 激励条件**：待设计侧给出有来源数值后冻结；当前 `filled_values=0`，本单**不预设**频率、上升沿与带宽。

## 一、测量点（位置锚定 A2 实测几何，见 stage_c_plan.json 的 measurement_points）
- MP-01：U2.30 源端 BLUE 对 GND 时域波形（含上升沿 / 过冲 / 振铃）
- MP-02：R8.1 负载端 BLUE 对 GND 时域波形（与 MP-01 同步、通道延迟校准）
- MP-03 / MP-04：BLUE 两个换层过孔近端 H 场扫掠（固定探头高度与步进）
- MP-05：对面参考铜最低覆盖段近场扫掠（与 MP-03/04 同设置对照）
- MP-06：3V3 电源轨纹波对照（排除电源耦合误判）

## 二、每点须交付
1. 原始采样数据（CSV / TDMS / 仪器原始二进制），截图不能替代。
2. 仪表型号、带宽、采样率 / RBW、探头型号与电容、地弹簧接法、触发、环境条件与标定照片。
3. 测量点相对 A2 坐标的位置说明。
4. 签署 attestation：`original_file` / `signer` / `date`（YYYY-MM-DD）/ `original_sha256`（64 位小写 hex）。

## 三、与 inbox 槽位交叉（不得重复计数或互相替代）
- `inbox/5`：L3 三色电流、C1c 有效容量、C1d 启动与负载阶跃。
- `inbox/4`：U3 / U4b / S2 结构实测。

## 四、禁止替代
Elmer 场求解结果、A2 几何覆盖比例、电源脚去耦回路直流网格复算、数据手册估算均不得写成实测，也不得据此声明 `proven_return_for_blue=true`。
