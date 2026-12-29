# P0.3 CLI live 启动尝试与 V07/V09 验证启动

- 时间：2026-12-22 15:24 GMT+8。
- 使用：boardcraft v3.0.2；本次适用 PCB-V07 阶段门槛、PCB-V09 六类工程审查、PCB-V08 双门槛边界。
- 结果：**CLI live BLOCKED；V07/V09 当前修订候选 26 均 BLOCKED；生产 HOLD。** 未降低门槛、未改原版、未关用户窗口、未改安全策略、未提交未推送。

## 一、CLI live 启动尝试

检测到本机大陆版 JLCEDA Pro：

- 可执行文件：`E:/Software/lceda-pro/lceda-pro.exe`
- 版本：`4.1.128.eafc08c8`
- 端点：`JLCEDAPro77507ed2`
- `doctor.connected=false`，无运行中的 EDA 进程。

按用户指示执行一次 `lceda-pro activate`，结果是：

```text
SPAWN_OWNER_FAILED: Failed to spawn the server copy: spawn EPERM
PROGRAM BLOCKED BY SECURITY POLICY - WMIC.exe (C:\WINDOWS\System32\wbem\WMIC.exe)
```

原始证据：`probes/activate-blocked.log`。按宿主策略要求，未重试、未通过其他 shell/脚本启动、未尝试绕过黑名单。因此没有 live 会话、没有当前修订 DRC、没有 `session list` 可查会话。

## 二、离线门禁与报告（不能替代 live DRC）

以下命令均在 `contest/BoardCraft` 或用绝对路径执行，Python 为 `D:/software/Programming/python.exe`，依赖 `PYTHONPATH=E:/Temp/BoardCraftGeometry`。

| 命令 | 结果 | 证据 |
|---|---|---|
| `python -B ../../engineering/tools/check_pcb_rule_gate.py` | PASS（仅文档规则入口，明确不是几何/DRC） | `probes/rule-gate.log` |
| `check_pcb_stage.py examples/F_Pulse_R2/evidence/stage-layout.json --pcb .../evidence/layout/layout.epcb2 --stage layout` | PASS（原始 F R2 布局快照） | `probes/v07-layout-original.log` |
| `check_pcb_stage.py examples/F_Pulse_R2/evidence/stage-final.json --pcb .../BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2 --stage final` | PASS（原始 F R2 修订） | `probes/v07-stage-original.log` |
| `check_pcb_stage.py ... --pcb .../B_c26/pcb/PCB1.epcb2 --stage layout/final` | BLOCKED：`pcb artifact must be the current source passed with --pcb` | `probes/v07-layout-b26.log`、`probes/v07-stage-b26.log` |
| `tools/project_gate.py examples/F_Pulse_R2 --recompute --report ...` | PASS（routing/pin_roles/pin_parity/reopened/track_classes/gif/rule_gate/layout/final/engineering 全 ok） | `probes/project-gate-f-r2.json`、`probes/project-gate-f-r2.log` |
| `tools/pulse_preflight.py --r2 --check` | HOLD：USB1 插合深度、LED1 亮度/钢网、SW1/SW2 装配、C1/C3 有效电容未关闭 | `probes/pulse-preflight-r2.log` |
| `tools/quality.py --check` | 五份归档复算 PASS，production HOLD | `probes/quality-check.log` |
| `tools/electrical.py --check` | 五份归档复算 PASS，production HOLD | `probes/electrical-check.log` |
| `tools/quality.py <B_c26> --out <new dir>` | 31/31 点，coverage 31.0%，veto []，production HOLD | `probes/quality-b26-offline.log`、`offline-quality-b26-1522/quality.json` |
| `tools/electrical.py <B_c26> --out <new dir>` | 140 pins、5 bypass candidates、5 paths、2 review items，production HOLD | `probes/electrical-b26-offline.log`、`offline-electrical-b26-1522/report.json` |

## 三、V07 判定

- 原始 F R2 的历史布局/最终阶段记录通过离线覆盖与哈希检查；这只能证明**历史记录自身一致**，不能追认候选 26。
- 候选 26 的 layout/final 阶段门禁均 BLOCKED：现有阶段记录没有绑定到 `B_c26/pcb/PCB1.epcb2`。
- 未关闭项：当前修订 live DRC、逐器件装配工具净空、逐电源脚物料/有效容量/稳定性依据、与候选 26 绑定的当前 V07 stage 记录。
- 判定：**BLOCKED**。

## 四、V09 判定

- 原始 `stage-final.json` 的 PI/SI/EMC/THERMAL/FAB 均为 pass，但绑定的是原始 F R2 修订，不可移植为候选 26 的 V09 结论。
- 候选 26 已有离线质量/电气设计数据报告，但范围仅为设计数据复核；没有 live DRC、没有场求解、没有实测。
- 未关闭项：候选 26 当前修订的 PI/SI/EMC/THERMAL/FAB 证据、live DRC 与飞线、BLUE 近端回流/EMC 场求解、共同制造条件与分差。
- 判定：**BLOCKED**。

## 五、机器可读结论

`verdict.json` 汇总了 CLI live、V07、V09 的状态、证据路径和未关闭项。整体为 `BLOCKED`，`production_release=false`。

## 六、下一步

1. 用户手动打开嘉立创专业版客户端；或从 Security Center → Command Security → Program Blacklist 移除 `WMIC.exe` 后由我重试。
2. 在已有桥接上复跑 A/B live DRC、飞线、140 脚网表与当前修订导出。
3. 为候选 26 新建/更新 V07 stage 记录和 V09 六类证据，不能用刷新哈希或复制历史记录代替复审。
4. 全部当前修订证据齐全后再谈排名与分差；在此之前生产 HOLD。

本轮未修改工具源码、候选 26、原版或任何全局配置。
