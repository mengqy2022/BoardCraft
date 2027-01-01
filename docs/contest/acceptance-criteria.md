# 验收标准汇总

> **口径时点**：2027-01-01（`HEAD=cad58ab`）。本文件汇总 [目标验收表](../赛事/目标验收表.md) G-00～G-19 的判据，并给出公开仓当前可复跑的验收命令；原始逐项结论以目标验收表为准，不改写历史。
> **状态纪律**：`PASS` / `PARTIAL` / `FAILED` / `NOT_EXECUTED`，待主办方解释用 `NEEDS_ORGANIZER_CONFIRMATION`。离线静态回放与模型复算**不是本次在线 EDA DRC**。

## 1. 赛事目标验收判据（G-00～G-19）

| 分组 | 编号 | 可判定判据 | 当前状态摘要 |
|---|---|---|---|
| 立项与开源 | G-00 / G-01 / G-12 | 立项日与内容原始日期分层如实；中文 README、验收表、连续 Commit；公开仓可访问 | 项目层 2026-12-11、内容层 12-08 / 12-10；02-1 认定 `NEEDS_ORGANIZER_CONFIRMATION`；仓库公开，`cad58ab` 待推送 |
| 三最小案例 | G-02 / G-03 / G-04 | `test_route_rules` 10/10、`test_pcb_stage` 1/1、`test_schematic_drc_evidence` 4/4，退出码 0 | **PASS**（10/1/4） |
| 电气与 DRC | G-05 / G-06 | STM32 工程 5 分区 / 15 关键网名 / 全电源脚已连；DRC 0 error、0 短路、warn 逐条分类 | **PASS（按既有 EDA 证据）**；本次未重跑在线 EDA |
| 视频与话题 | G-07 / G-08 | 主片真实功能演示、话题 `#嘉立创EDA AI生态热身赛` 在 README 与视频说明一致 | 主片已生成核验；**发布待本人完成（C11）** |
| 许可与表单 | G-09 / G-10 | CC BY-SA 4.0 署名与来源披露；报名表单字段真实且与仓库一致 | 许可合规；G-10 已降级为「表单字段真实，模型级兼容性未验证」 |
| EDA 接入与能力 | G-11 / G-13 | 明确「非插件 / Agent 层 / CLI 驱动」；提示词示例库与绘制能力 19 项 OK | **PASS** |
| 过程与案例增量 | G-14 ～ G-19 | 真实制作 GIF、B/C/D/E 复现与重画证据链 | 历史证据按原日期保留；GIF/原题包等属本地归档，公开仓按 [SOURCES.md](../SOURCES.md) 披露边界 |

## 2. 公开仓复跑命令（当前可执行）

```bash
python -B tools/selfcheck.py                     # 8/8 PASS：语法/单测/集成/JSON/配置/链接/路径/Skill 引用
python -B tests/test_route_rules.py              # 10 tests OK
python -B tests/test_pcb_stage.py                # 1 test OK
python -B tests/test_schematic_drc_evidence.py   # 4 tests OK
python -B tools/boardcraft.py check --coverage   # 86 条规则映射、9 条机械判据
python -B model-compatibility/run_suite.py       # 宿主级 Case01-03（需 HALF_OFFLINE EDA CLI）
```

核心 223 项单测命令与 6 条主检查命令见 [README.md](../../README.md) 第 9 节与 [tools/README.md](../../tools/README.md)。

## 3. 双口径与不可越界项

| 口径 | 数值 | 恢复条件 |
|---|---|---|
| 公开仓现行 | **223/298** 单测、**6/14** 主检查、**8/8** 自检（含 9/9 已执行集成检查） | 当前默认 |
| 完整归档恢复 | **298/298** 单测、**14/14** 主检查 | 需将 `E:\BoardCraft-Local-Evidence-20261230\` 按原相对路径回仓后执行 `python -B tools/selfcheck.py --full`，当前 `NOT_EXECUTED` |
| 模型级 E2E | 腾讯 `hy4.1-flash` 3/3 PASS（宿主注入标识、非第三方盲测，3 份 16 字段记录 `status=PASS`）；OpenAI/Codex 与历史混写轮次 `NOT_TESTED` | 其余需可核验底层模型标识的宿主按同一套件补跑 |
| 在线 EDA 闭环 | 宿主级 3/3 PASS（`host_execution.host_status`） | 不把宿主轮次当模型 PASS，不把离线单测当在线 DRC |

## 4. 交付边界（不构成软件交付条件）

本软件仅提供绘图与静态设计检查能力，**不含投板前实物测试、板厂书面原件、钢网或样件实测门禁**；具体硬件项目的制造验收由责任方另行管理，不以设计侧复算或资料页冒充。`production_release` 恒为 `false`。详见 [能力边界与功能状态](../能力边界与功能状态.md) 与 [limitations.md](../limitations.md)。
