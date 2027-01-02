# 原创性、许可与新旧项目功能差异表

> **口径时点**：2027-01-01（`HEAD=cad58ab`）。由 [SOURCES.md](../SOURCES.md)、[provenance.json](../../provenance.json)、[质检与触发边界](../质检与触发边界.md) 与 [能力边界与功能状态](../能力边界与功能状态.md) 重编，**不改写任何历史记录**。
> **纪律**：无法证明为本次新增的内容一律不计入「本次新增」；第三方内容保留原权利人条款；日期按项目层/内容层分层如实标注。

## 1. 来源分层

| 层次 | 内容 | 来源与许可 | 与参赛标的的关系 |
|---|---|---|---|
| 上游方法论底座 | `boardcraft v3.0.2`（创建 2026-11-01、发布 2026-11-19） | 作者自有前期作品，CC BY-SA 4.0，见 [LICENSE.txt](../../LICENSE.txt) 与 [provenance.json](../../provenance.json) | **已披露的上游依赖，不是参赛标的**；认定口径 `NEEDS_ORGANIZER_CONFIRMATION` |
| 立项主体（2026-12-11） | `boardcraft-contest v1.0.0`：STM32F103 实战工程、规则驱动实证、可运行验证套件与参赛材料包 | 作者原创；内容层原始日期 2026-12-08 / 12-10 如实保留并标 `inherited_on=2026-12-11` | **参赛标的** |
| 第三方与复用案例 | C 例立创 GD32E230 开发板（目录级 GPL 3.0 边界）、D/E 考证练习题、嘉立创器件库与厂商资料 | 见 [SOURCES.md](../SOURCES.md) 逐项署名与目录级许可边界；原题包与原考试工程**不随公开仓分发** | 仅作复现/对照与规则验证；原电路设计权归原权利人 |
| 规则与参考索引 | 工作区硬件规则文档、TI 参考资料索引 | 见 [SOURCES.md](../SOURCES.md) 与 `references/sources.md` | 引用与核对依据，不复制原文充当原创 |

## 2. 许可与分发边界

- 仓库自有文字、规则和辅助代码按 **CC BY-SA 4.0** 共享（[LICENSE.txt](../../LICENSE.txt)）。
- C 例仅 `examples/C_GD32_4Layer/repro_codex/BoardCraft_C_Codex/` 按上游 GPL 3.0 条件提供，其余自有内容仍按 CC BY-SA 4.0，不因同目录整体改授 GPL 3.0。
- D 例原样板严禁上电；D/E 原题包与提取文本不随公开仓分发，未取得独立再分发授权文本，不以「提交人表示可以公开」替代权属证明。
- 历史评审包内 Gerber/钻孔等成品资料仅作历史设计审查记录，**不是软件交付条件或制造放行依据**。

## 3. 新旧项目功能差异表（四列完整版）

> 对照基准：参赛前的 `boardcraft v3.0.2` 与 2026-12-10 参赛材料包。下表只把有明确证据支持的项目计入「本次新增」。

| 功能 | 旧项目已有 | 本次新增 | 实际验证 |
|---|---|---|---|
| 规则库与 86 条规则映射 / 9 条机械判据 | 底座 `profiles/catalog.json`、`tests/test_route_rules.py`、`tests/test_pcb_stage.py` 已有 | 无（原样纳入并保留署名，不计入新增） | `python -B tools/boardcraft.py check --coverage` rc=0；`test_route_rules` 10/10、`test_pcb_stage` 1/1 |
| 三最小案例（规则路由 / PCB 阶段门槛 / DRC 证据） | `test_schematic_drc_evidence.py` 为 2026-12-10 材料包新增，另两项来自底座 | 无（属立项时继承内容，不计入本轮新增） | 三命令 10/1/4 OK；见 [离线测试案例](../离线测试案例.md) |
| 嘉立创 EDA CLI 会话驱动与实机读写 | 无 | **新增** `tools/eda_cli.py`、`tools/eda_driver.py` 与 `tools/boardcraft.py live/doctor`，支持半离线会话、文档树激活、原理图/PCB 图元读写与保存 | 宿主级 Case02 真机修改 U6.7 并磁盘重开一致；`tools/boardcraft.py doctor` rc=0；见 [模型兼容性证据](model-compatibility-evidence.md) |
| 任务规则路由与专项规则扩展 | 底座有基础分类 | **新增**按当前工程逐器件/全部网络/真实板层生成任务规则清单，专项丝印/RF/FPC 按证据加载 | 86 条映射与 `profiles/rule_check_map.json`；`tools/selfcheck.py` 配置检查 PASS |
| 阶段证据门禁与 V09 六类审查 | 无完整门禁 | **新增** `tools/contest_evidence.py`、`tools/project_gate.py`、`tools/single_page_gate.py`、`tools/check_v09_review.py`，缺证据即 `blocked`，不以 DRC 零错误代替 | 公开仓 9/9 已执行集成检查 PASS；8 条归档依赖检查 `NOT_EXECUTED`；见 [验收标准](acceptance-criteria.md) |
| 电气逐脚供电/去耦与质量/跨板静态评估 | 底座有基础几何工具 | **新增** `tools/electrical.py`、`tools/b_electrical.py`、`tools/quality.py`、`tools/transfer.py`、`tools/pulse_preflight.py` 等离线复算与跨板对照 | `tools/electrical.py --check`、`tools/transfer.py --check`、`tools/pulse_preflight.py --r2 --check` rc=0；见 [跨工程电气评审](../跨工程电气评审.md)、[PCB质量评估](../PCB质量评估.md) |
| 三代表案例公开仓可复现说明与负例体系 | 历史案例解读散落本地 | **新增** [B_STM32_MinSys](../../examples/B_STM32_MinSys/README.md)、[D_0_20mA](../../examples/D_0_20mA/README.md)、[F_Pulse_R2](../../examples/F_Pulse_R2/README.md) 与首页收敛；D 例 U6.7 错网正反例 | 三份 README 只列实测 rc=0 命令，归档依赖门禁标 `NOT_EXECUTED`；Case02 完成错网修正闭环 |
| 统一条件 E2E 与模型兼容性分层框架 | 无 | **新增** `model-compatibility/`（16 字段 Schema、providers/cases/expected/runs/reports、`run_suite.py`） | 宿主级 Case01–03 3/3 PASS；腾讯 `hy4.1-flash` 模型级 3/3 PASS（宿主注入标识、非第三方盲测），其余 `NOT_TESTED`（不按宿主反推模型） |
| 八项统一自检与测试三层分类 | 无 | **新增** [tools/selfcheck.py](../../tools/selfcheck.py) 与 [tests/classification.json](../../tests/classification.json)（契约分层，不移动被引用文件） | `python -B tools/selfcheck.py` → 8/8 PASS / 0 FAIL / 0 NOT_EXECUTED（223/223 单测、503 链接、108 路径、322 Skill 引用） |
| 多宿主 Skill 接入与安装指引 | 底座仅单宿主 | **新增** [SKILL.md](../../SKILL.md) 依赖与 WorkBuddy / Codex / Claude Code 安装表、公开仓命令双口径 | 逐条实测 11 条离线命令，7 条归档依赖标 `NOT_EXECUTED`，未放宽检查器 |
| 演示主片与发布材料 | 55 秒历史演示 | **新增** 223.916667 秒静态背景版 v3 软件介绍主片（SHA-256 `e41ed54ee7ee4a424cfe3c4b851aa9e69a9e6854bef73dfe96ada92360c78e9e`，封面 `a4eaeb60875cf526ac2eff3ad44212296d5ae8c970187a9e20520acd6d8426dd`，8 文件登记见本地归档 `现行发布基线_SHA登记.md`）与 [视频说明](../视频/视频说明.md)、[视频提交清单](video-submission-checklist.md) | 初版 v3 抽帧/音轨核验完成，视觉整改实测参数、8 文件 SHA 与 AAC 音轨流复制一致；**发布待本人完成（C11）** |

## 4. 原创性声明

本轮新增内容由参赛者在本工作区独立编写并逐条留证；底座规则库、第三方案例与器件库按第 1–2 节如实披露与分层授权，不将继承内容或第三方成果宣称为本次新增。完整提交历史见 [赛事开发时间线](../赛事/赛事开发时间线.md) 与 `git log`。
