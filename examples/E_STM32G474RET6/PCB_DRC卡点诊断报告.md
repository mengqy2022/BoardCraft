# 例子 E 原理图/PCB DRC 卡点诊断（2026-12-16）

> 本文是 2026-12-16 的阶段记录。项目标识和临时备份不随本次发布，核验结果见[归档数据](evidence/verification-1216.json)。与[独立复现版](repro_codex/README.md)分开阅读。

## 结论速览

| 项目 | 状态 | 证据 |
|---|---|---|
| 原理图 DRC | **0 error / 0 warning（通过）** | `evidence/最终原理图核验.json` |
| 原理图导线网名 | 175 根导线，每根恰好 1 个网名 | 同上 |
| PCB DRC | **未通过**：16 Clearance + 2 Connection | `evidence/最终PCB核验.json` |
| PCB 网表/铺铜 | 40 网络、GND 53 脚、顶/底铺铜均 GND、Netlist Error 0 | 同上 |

原理图侧：181 条 `ONENETNAME` 已归一为 0；剩余 6 条单端预留网线已按工程意图把引脚标为 No-Connect 并移除导线，`SHOWDANDLING` 归零。

## PCB 18 条剩余错误的构成

1. **13 条 Slot Region to Track**（主卡点）
   - 4 个属于 USB1（TYPE-C 16PIN）的金属化槽孔固定脚：`c91d3c099cdbea5ae40/41`、`e1b46159b0c0669de40/41`，全局坐标 y≈24.82。
   - 2 个属于安装孔/排针：`efb1ac8273ed2129e55/56`，全局坐标 x≈143.45、y≈200/223.6。
   - 冲突信号：GND、VBUS1、VBUS2、EXT_BAT、PA6、+3V3。
   - 当前规则集 `JLCPCB Capability(Two Layers Board)` 中 `Track↔Slot Region = 0.3 mm`（约 11.8 mil）。走线实测间距 0 / 5.1 / 5.6 / 6.4 / 10.2 mil，均不达标。
   - 根因：原工程封装把机械固定槽孔与信号焊盘排在同一 x 位置，信号线从焊盘向板内走线时必然进入槽孔的 0.3 mm 禁布带；自动布线器未把槽孔当障碍。

2. **3 条 SMD Pad to Track**：`EC_S` 对 `U7_A` 4.5–5.7 mil、`UART_RXD` 对 `R9_2` 4.6 mil、`UART_TXD` 对 `R15_2` 5.9 mil；规则要求 0.152 mm（约 6 mil）。属可手工微调的局部问题。

3. **2 条 Connection Error**：`TFT_DC` 的 `U5_10` 与 `P1_6` 同网未连通（1 根飞线）。

## 已验证无效的 8 种手段（均保留最终设计不变）

| 手段 | 结果 |
|---|---|
| 手工把 USB 走线平移绕开槽孔 | 槽孔冲突减少，但新增 4 条撞 CC1 / USB1_A5/B7/B8 |
| 6 个槽孔设 GND 网络 | DRC 完全不变（同网络对象仍检查间距） |
| 规则槽孔档位 0.3→0.15 mm（同规则集已有值） | API `overwriteCurrentRuleConfiguration` 返回 false，未生效 |
| 槽孔 `hole:null` / `metallization:false` / 缩小铜环 | DRC 完全不变（按孔几何判定，不看这些属性） |
| 临时把槽孔当表层焊盘使布线器避开后整体重布 | 回到 16+2，无改善 |
| 建 6 个禁布区后整体重布 | 恶化到 47 Clearance + 55 Connection（34 条器件压禁布区） |
| USB1 旋转 90° 后整体重布 | 16→13，但新增 2 条固定脚越出板框（不可用） |
| 缩小安装孔铜环 / NPTH | DRC 完全不变 |

## 真正可行的解法（需确认，涉及机械匹配）

- **A（最快达成 DRC 全过）**：改封装里 6 个槽孔/安装孔焊盘的位置，把它们移出信号焊盘阵列，再整体重布。代价：机械孔位置与实配连接器不再一致。
- **B（工程上最正确）**：改用不带金属槽固定脚的连接器封装（并同步原理图封装/BOM），保持机械匹配；改动范围更大。
- **C（不满足目标）**：保留原封装与残留 DRC，如实记录为未通过。

当前工程已恢复到干净基线（16 Clearance + 2 Connection），所有试验备份在 `evidence/backup_20261216/`，诊断脚本与原始输出在 `evidence/tmp/`。
