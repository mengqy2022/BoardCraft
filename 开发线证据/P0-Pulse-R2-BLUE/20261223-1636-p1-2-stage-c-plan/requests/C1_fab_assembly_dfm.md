# 阶段 C-1 作业单模板：板厂 / 装配厂 DFM 与能力版本

> **TEMPLATE_NOT_ORIGINAL_NOT_ATTESTATION**：本文件是空白请求模板，**不是**责任方原件、DFM 报告或签署 attestation；不得计入契约证据或 attestation 槽位。

**致**：PCB 板厂 + 贴片厂 / 钢网厂（责任方签署）
**绑定 PCB SHA-256**：`2e186399c2d2df3456c3bb820daac289cdf39eb3c32e5c9359c0058f2a280ab3`

## 一、请交付原件（每项注明版本号 / 生效日期 / 签署方）
1. 板厂能力版本：层叠、Dk/Df、铜厚、阻焊、槽孔与外形公差（与 preflight 输入②、inbox/U2、阶段 A1 共用同一份版本）。
2. 板厂 DFM 报告：0.50 mm 钻刀 / 0.70 mm 刀程 NPTH 槽、镀后成品槽宽、铜到边与阻焊桥。
3. 钢网开口图：LED1 六垫及 USB1/SW1/SW2，含开口尺寸、比例、钢网厚度（与 preflight 输入③、inbox/3 交叉）。
4. 1:1 贴装图与首件极性照片：LED1 公共阴极、USB1 焊端重叠、SW 触点方向（与 inbox/3、inbox/4 交叉）。

## 二、共同制造条件（双方分别书面确认）
- 板厂确认签署方：<填：板厂签署方>　日期：<填：YYYY-MM-DD>
- 装配厂确认签署方：<填：装配厂签署方>　日期：<填：YYYY-MM-DD>
- 共用能力版本原件文件名：<填：文件名>　SHA-256：<填：64位小写hex>

## 三、禁止替代
公开工艺能力网页、cam.json 设计复算、设计侧自评 DFM、场求解结果均不得替代责任方原件。

## 四、回填
原件与四字段 attestation（`original_file` / `signer` / `date` / `original_sha256`）到位后，用 `stage_c_plan.py` 的 `validate_stage_c_result` 验收；本模板不自动关闭契约或生产 HOLD。
