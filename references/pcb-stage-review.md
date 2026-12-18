# PCB 阶段审查

在布局完成且大规模布线前保存 layout 快照，在重铺、重开成品后另存 final 快照。不能用成品回填先前未执行的检查。

```sh
python tests/check_pcb_stage.py evidence/stage-layout.json --pcb layout.epcb2 --stage layout
python tests/check_pcb_stage.py evidence/stage-final.json --pcb final.epcb2 --stage final
```

- **PCB-V07** 每个阶段以当时的原生文件和独立清单为基准，逐器件检查实体、装配净空，逐电源脚记录电源入口、有效去耦、供电铜对象、接地过孔和返回地脚的完整路径。列出层数选择证据。报告格式见[测试夹具](../tests/test_pcb_stage.py)，夹具数据不可作为工程证据。
- **PCB-V08** 规则检查与实际 EDA DRC 分开留证。原理图和 PCB 网表逐脚对应，完整 PCB DRC 开启连通性并另查飞线。首次通过后做适用泪滴，重铺，重新检查。录制前后核对工程哈希、图元、网表和 DRC。
- **PCB-V09** 按[核验与交付](verification.md)分别提供电气、PI、SI、EMC、热、制造与装配证据。缺项、过期、待核均阻断对应阶段。

脚本只核实结构、覆盖与文件摘要。阶段快照、工程判断及当前 EDA 结果分别负责。
