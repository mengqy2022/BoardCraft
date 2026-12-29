# P1-2 计划与 BLUE 近端回流离线可复放基线

**结论**：`PLAN.md` 与 `blue_return_baseline.json` 已落盘；**场求解本身、实测与 DFM 未执行**，不构成 P1-2 关闭。基线自检 3/3 PASS。

## 产物

| 文件 | 用途 |
|---|---|
| `PLAN.md` | 阶段 A 输入准备 / B 场求解与收敛 / C 实测 & DFM 计划，逐阶段列输入、验收、责任方与依赖 |
| `blue_return_baseline.py` | 从 6 份当前证据重算离线几何基线，校验 `pcb_sha256` 跨证据一致 |
| `blue_return_baseline.json` | 输入 SHA、12 项数值锚点、当前证据**不含**的 6 类内容、场求解所需 5 类输入 |
| `negative_probes.json` | 篡改 `pcb_sha256` 被拒、数值锚点随输入变化可检出、未变异基线通过 |

```bash
"D:/software/FreeCAD 1.1/bin/python.exe" -B runs/P0-Pulse-R2-BLUE/20261222-2350-p1-2-plan/blue_return_baseline.py --self-test
```

## 关键数值口径（已避免两套差值）

- `copper.json` 的 BLUE 是舍入值 14.142；候选 26 精确长度取自 `../20261222-0915-r2/selected_c26.json` = **14.142438 mm**，基线 14.320985，差 **0.178547 mm / 1.2468%**（约 1.25%）。基线脚本同时记录舍入锚点与精确值，不用舍入值冒充精确差值。
- 0 直角、117 paths、7 loops、GND 面积 1771.498 / 2208.52 mm²、48 过孔、55 泪滴、13 neckdowns、最小焊盘间距 9.044 mil。
- **7 个 loops 全是电源脚去耦回路，`loops_mentioning_blue` 为空**：当前证据没有 BLUE 近端回流的专用路径/过孔记录，因此离线基线不能替代场求解。

## 边界

纯离线抽取与复算，不跑 EDA、不做场求解、不证明样机性能/仿真/合规；不改变 V09 六类结论、契约状态与生产 HOLD。阶段 A/B/C 未落盘前不进入 P1-3；材料授权、`SOURCES.md` 澄清、preflight 四组、共同制造条件与组织意义独立复核仍未解除。
