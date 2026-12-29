# 阶段 C-3 作业单模板：EMC 认证与热实测计划

> **TEMPLATE_NOT_ORIGINAL_NOT_ATTESTATION**：本文件是空白请求模板，**不是**测试报告、认证结论或签署 attestation；不得计入契约证据或 attestation 槽位。

**致**：EMC / 热责任方（责任方签署）
**执行状态**：`execution_allowed=false`。仅在 A1 原件、A3 有来源数值、B 两档网格收敛、C1 共同制造条件冻结、C2 样机实测关闭后，方可执行并出报告。

## 一、冻结后需交付
1. EMC 预扫描与认证范围 / 标准 / 场地 / 限值计划及原始记录。
2. 热实测点、热电偶布置、环境箱与稳态判据计划及原始记录。
3. 每项附仪表/探头设置、环境条件、原始数据与签署 attestation。

## 二、前置门禁（全部为 True 才允许执行）
- `a1_originals_closed`：<填：false>
- `a3_sourced_values_closed`：<填：false>
- `b_two_mesh_converged`：<填：false>
- `c1_common_manufacturing_conditions_frozen`：<填：false>
- `c2_prototype_measurements_closed`：<填：false>

## 三、禁止替代
热仿真估算写成实测、近场扫描写成认证通过、未冻结设计/制造条件下出结论。
