# Pulse R2 · 候选 26 独立复核

2026-12-22，复核参赛版 `77d3367` 和 [WorkBuddy 回交](../20261222-0915-r2/README.md)。全局 boardcraft v3.0.2，参赛版 boardcraft-contest v1.0.0。候选 26 的几何收益和原生 DRC 结果可复现。自动验收程序退回修正，暂不排名或放行生产。保留原版。

## 实际复核

- [判定与摘要](independent-review.json) · [规则入口](gate.json) · [几何和底层 Gerber](geometry.json) · [输入摘要](input-digests.json)。原工程和回交目录共 53 个文件摘要保持不变。A 经保存后与原 PCB 仅两处 POURED 不同，工程元数据更新了 PCB 时间和版本。A/B 的 PCB 图元差异仅涉及 BLUE 的线、孔、泪滴及重铺生成的铜区。其余 194 条线、46 个孔和全部器件保持一致。
- 嘉立创专业版 4.1.128.eafc08c8 在独立临时副本重跑[泪滴前 B](B-first-independent.json)、[保存后 A](A-cli.json)、[保存后 B](B-cli.json)。36 个器件、140 逻辑脚及 UID 一致，原理图与 PCB 检查均无报错，零飞线。复算泪滴得到同一批 5 个对象，重放结果和保存后 B 的差异仅为两处派生铜区。检查了回交的保存与重开记录，未重复写入原件。
- [重跑候选集](regenerated.json)逐字节一致，56 个可筛选项中 10 个短于原版。旧清单索引 26 在新清单为索引 4。走线 14.320985 → 14.142438 mm，6 → 5 段，2 个过孔不变，最小异网间距均为 9.217 mil。底层归档和本次导出均核对了逐段端点、线宽和 48 个过孔中心。保存主地铜未被导出图形覆盖的比例两版均低于 0.000001%，符合小于 0.1% 的项目检查。
- [A 网格](A-mesh.json)和[B 网格](B-mesh.json)的 5 路电源脚直流回地估算稳定。依据已舍入数据，两版 6/4 mil 网格的最大相对差约 0.0109%。不能据此证明 BLUE 信号回流或 EMI。BLUE 对侧 GND 投影并非全程覆盖，仍须按实际边沿与近端回流评估。
- 重跑了 [2 项副本应用](test_blue_route_apply.txt)、[10 项候选生成](test_blue_route_candidate.txt)、[7 项 CLI 封装](test_eda_cli.txt)测试，均通过。未重跑 WorkBuddy 所列全仓 188 项。

## 退回项

[以下反例](gate-probes.json)只在临时目录或模拟返回值上执行，未修改真实工程。

1. `tools/blue_teardrop_rebuild.py:40` 传入 A 的首检给 B，或返回失败且缺少 drc 字段，仅有 rat.total=0，均生成了 5 个泪滴。首检应绑定输入 PCB 摘要和板 ID，要求明确成功、空 DRC 数组和完整的零飞线结果，缺项即停。
2. `tools/gerber_consistency.py:61` 从底层副本删除一个过孔闪光，仍得到 pass_gate=true。原因是统计了焊盘等全部闪光。应按层、坐标与孔径逐个核对过孔特征，另核走线宽度、线段和实际铜区。
3. `tools/eda_cli.py:73` 在模拟返回成功但 value 为空对象时继续通过。应强制检查 value.ok、summary.error、warning 及目标文件身份。
4. `result.json` 的 ranking_blockers 为空，和未确认制造条件相矛盾。原离线质量页还缺少本次 CLI 记录。冻结对照引用的是泪滴前版本，后续应另附最终摘要。原 F R2 的 evidence/layout/layout.epcb2 和 stage-layout.json 确实存在。比对候选，归档的 36 个器件、143 项焊盘网络、60 项层定义、112 项属性、18 项规则一致。该历史证据可用于核对布局，不能代替本版 V07、V09 或制造验证。

建议先修前三个门禁并加入负例回归，再补同版证据和验收记录。无需重布候选 26。
