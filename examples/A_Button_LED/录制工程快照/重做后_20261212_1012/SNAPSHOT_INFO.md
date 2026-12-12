# 重做后工程快照（2026-12-12 10:12）

例子 A 因原录制工程存在电气/DRC/器件不符缺陷，按用户选择 A 整体重做。本目录是重做后的完整工程快照，供 clone 后核验。

## 变更摘要

- **原理图**：改在 `Schematic2/P1`（标准 A4 图框 + 完整标题栏）绘制；不再用手写文字块伪造图框信息；简单电路不拆分块（SCH-01 / schematic-examples 小模块规则）。
- **器件**：6 个全部用立创商城 C 编号经 `lib_Device.getByLcscIds` 精确命中，型号/封装/参数逐项与提示词一致（见 `evidence/重做_立创C编号选型.json`）。
- **电气**：逐脚网表 6 器件 / 14 引脚 / 4 网络全部正确（LED 极性、SW1 内部两组、C1/C2 并联均核对）；见 `evidence/重做_原理图网表_JLCEDA.json`。
- **PCB**：新建 `PCB2` + `Board2` 关联 Schematic2；板框 1200×800 mil；走线端点全部落在焊盘；KEY 网走线连通；双面 GND 铺铜已重建；`pcb_Drc.checkDetailed` 结果 `state=passed`、`totalCount=0`（见 `evidence/重做_PCB_DRC.json`）。

## 快照内容

| 项 | 值 |
|---|---|
| 快照时间 | 2026-12-12 10:12（GMT+8） |
| 工程 | `BoardCraft_LED_Rec_1797036661277`（.eprj3 文件夹格式） |
| 原理图 | `sch/Schematic2/P1.esch2`（重画，有效页） |
| PCB | `pcb/PCB2.epcb2`（重做，1200×800 mil，DRC 0） |
| 原 `PCB1` / `Schematic1` | 保留但不再作为交付依据 |
| 文件清单与哈希 | `SHA256SUMS.txt` |

## DRC 口径（如实）

- **原理图**：普通 DRC 通过（`check(false)=true`）；严格模式 `check(true)=false`，唯一一条 `ATTRMATCHCODE` warning 来自 J1 库符号（立创 C124375）自身的属性匹配提示，非电气错误。已逐脚网表核对电气正确；为保持提示词指定型号，不替换为其他排针。
- **PCB**：详细 DRC 零违规（`state=passed`、`totalCount=0`）。

## 复现

用嘉立创 EDA 专业版 v4.1.126 打开快照中的 `.eprj3` 工程，切到 `Schematic2/P1` 与 `PCB2`，分别执行原理图/PCB DRC 即可复验。
