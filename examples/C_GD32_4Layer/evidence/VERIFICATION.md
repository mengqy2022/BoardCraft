# GD32E230 BoardCraft R1核验

工程63e3564e1900448a8e9e4127a0f4e66c；副本a4531257db454f83；嘉立创EDA专业版V4.1.60。原P1与原PCB不改，非DOCHEAD设计记录和逐脚网表一致。

- 原版基线DRC：1处孔到孔间距错误；副本最终DRC []，passed=true，见replay_final_drc.json。
- 36器件、178引脚网表项、52非空网络；180独立物理焊盘无相交／贴边。
- 同板框53.34×22.86mm，USB1/SW1/H1–H4基准一致；副本四层，原版两层。
- 四颗MCU电容移到顶层并逐脚核查实际供电／完整回地；四层地铜检查、Bottom USB参考采样131/131通过。
- 同层非过孔90度组合0，电源/GND仅20或10mil，连续真实节点间无混宽；53泪滴后重铺铜和完整DRC再次通过。
- 当前四层布局回放门禁layout4_gate.txt，最终阶段final_stage_gate.txt，规则门禁rule_gate_final.txt，模块routing_gate_final.txt分别通过。门禁证明覆盖/新鲜度，不是物理性能认证。
- 原生GD32E230_BoardCraft_R1.epro2、Gerber ZIP已导出和检查完整性，G1/G2存在；主要几何与最终源一致。校验值见verification.json。

详细取舍见ENGINEERING_REVIEW.md；紧凑间距0.174/0.251mm、MCU48去耦路径约3.33mm、某些GND路径较长、USB实际90Ω未计算，均未隐藏。没有把制造叠层／阻抗、负载载流、MLCC有效容量、起振、USB眼图、温升或EMC说成验证通过。样机未制造，交付为设计阶段学习比较，不作制造放行。

原电路归属、GPL3.0标签与平台并存条款见ATTRIBUTION_RESEARCH.md。公开教程署名及链接原项目，完整原始工程与原厂PDF保留本地。
