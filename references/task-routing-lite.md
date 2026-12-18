# 任务规则路由 · 精简版（赛事增量）

来源：赛事期间实战沉淀，首次成文于本作品。完整规则路由与编号全表见底座归因文档 `references/task-routing.md`（boardcraft v3.0.2）。

## 路由步骤

1. **取当前快照**：从当前工程读取器件清单、全部网络、图页类型与机械约束。判据：快照可逐项列出，不是凭记忆。
2. **分类任务**：按下表判定任务类型，可多选。
3. **生成规则清单**：只列本任务适用规则，逐条标注来源与理由。
4. **未知项单列**：无法归类的项单独列出，不强行套规则。

## 任务类型映射

| 任务特征 | 类型 | 必读参考 |
|---|---|---|
| 新板 / 电气功能或接口变更 | 设计闭环 | `evidence-loop.md` + `assets/DESIGN_EVIDENCE.md` |
| 原理图绘制、分区、排版、审查 | 原理图 | `schematic-style.md`（底座归因） |
| 嘉立创EDA 实时自动化 | EDA 驱动 | `eda-cli-driving.md` |
| 电源、GND、去耦、电容封装 | 电源 | `power-ground.md`（底座归因） |
| 差分、等长、晶振 | 信号 | `differential-crystal.md` |
| 布局、布线、重开 | 参赛 PCB | `layout-manufacturing.md`、`pcb-stage-review.md`、`verification.md` |
| 丝印及可见文字 | 丝印 | `pcb-silkscreen.md` |
| 核验与交付 | 验证 | `evidence-loop.md` |

## 判据红线

- 不用网名或频率单值决定高速 / RF / FPC；这类判定需真实资料与叠层证据。
- 规则路由覆盖检查不能替代 DRC 或 PCB 阶段审查。题目专属规则只用于对应案例。
- 路由脚本只验证分配与快照，不替代工程审查。
- 未知项单列是硬性要求：把不确定项伪装成已分类会导致漏检。

## 本版范围外

高压、隔离、DDR、专项 RF/FPC 不属于 boardcraft-contest 实战范围。遇到时列出缺口并转专项指南，不套用本版规则充当结论。

## 可执行入口

```sh
python tests/route_rules.py inventory.json --stage layout --output task_rules.json
python tests/route_rules.py inventory.json --stage layout --check task_rules.json --source current.epcb2
```

选择 inspect、schematic、layout、routing 或 final。清单 v2 绑定独立 Skill 名称与版本、工程源文件、完整 inventory 和启用参考正文的 SHA-256。生成清单后必须用第二条命令核对源文件和阶段。旧清单留作历史，按当前快照重新生成，不能改写原记录。识别到专项、未登记特征或证据不足时保留 needs_review。
