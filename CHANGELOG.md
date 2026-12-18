# BoardCraft 参赛版变更记录

## Pulse R1 · 厂家图纸核对与独立复查

- 补齐两阶段强制证据、物料身份、网名、坐标锁定和不适用项检查。新增 6 项回归测试，覆盖遗漏 BOM、替换物料、错误豁免、过期报告与 CLI 出错后的清理。复查脚本仅在启动前无服务且没有其他会话时退出本次启动的服务。
- 增加 `tools/live_pulse.py`，仅在临时副本重建铜区及检查双 DRC、飞线和网表。保存[本次 140 脚复查结果](examples/F_Pulse/evidence/live-cli.json)。
- 新增[投板前核对](examples/F_Pulse/PREFLIGHT.md)。四组事项尚未关闭。保留原始设计和终检证据。
- [交互页](review/index.html)增加厂家推荐焊盘对照、七个去耦支路、NTC 故障与串口预览。修正 USB 外壳槽孔的显示方向。提供 [51 秒演示](assets/pulse-review.mp4)及可复现的浏览器检查。
- 修复 Git 导出时两份参考文档的换行符与原始证据摘要不一致的问题，保留原始文字和校验标准。增加全新检出目录的离线检查工作流。

## 工作区更新 · Pulse、阶段审查与离线评审页

- 新增原创 F，保留 36 个器件的原生双层工程、两阶段审查、泪滴前后记录、23 帧回放、Gerber 评审包及可编译示例固件。
- 新增 `tools/project_gate.py` 和独立几何复算，检查未连接标记、物理脚覆盖、时间顺序、原生网络类、局部限宽、旁路回地及制造资料。保留 A 至 E 及 D 修正的历史结果。
- 新增 [离线页面](review/index.html)，支持七套工程、逐帧回放、历史基线对比、F 器件与网络定位，以及温度计算体验。未发布新 Release。

记录基于现有文件和 [Git 历史](https://github.com/mengqy2022/BoardCraft/commits/main/)。日期按项目本地开发日。版本沿用 boardcraft-contest v1.0.0，尚未创建正式发行包。

## 2026-12-18 · 复现、反例与工程检查

- 新收录 A～E 五例和 D 独立修正版的原生文件、CLI 导出、阶段检查及动图。保留 WorkBuddy 历史材料。
- 补齐 9 份规则参考。清单 v2 增加 Skill 身份、清单与参考摘要，未确认的专项进入待核。
- 新增引脚语义、原生网络类和成员参数、重开前后读数、逐脚对照及 GIF 检查。原样 D 的 U6.7 是明确失败用例。
- 增加 [可直接运行的评审入口](tools/judge_demo.py)、[演示视频](assets/boardcraft-contest.mp4)、[使用说明](docs/评审指南.md)和 [50 项离线测试](tests/)。
- 已知边界包括缺少独立布线前快照、工程阶段未关闭及 D、E 上游许可待核。见[完整复核记录](evidence/contest-audit/README.md)。

## 2026-12-15 至 16 日 · 练习题复现

- 记录 D 的连通性修复、E 的功能分框与规则配置，保留各轮 DRC 和未关闭项。冻结用于对照的历史基线。
- [D 历史记录](examples/D_0_20mA/README.md) · [E 历史记录](examples/E_STM32G474RET6/README.md) · [交接材料](handoff/README.md)

## 2026-12-12 至 14 日 · 案例与工具

- 新增 LED、STM32 及 GD32 板层比较案例，记录装配间隙、端点、铺铜及演示过程。[案例总览](examples/README.md)

## 2026-12-11 · 立项

- [首次提交](https://github.com/mengqy2022/BoardCraft/commit/5757150) 纳入作者的既有方法与 12 月 8 日、10 日的实证及测试素材。保留其[原始来源与日期](provenance.json)。
