# BoardCraft 参赛版变更记录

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
