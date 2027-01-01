# 核心案例 2 · D 系列 0–20 mA 错网负例

> 证明目标：BoardCraft 不止检查几何与 DRC，还能检出「DRC 0 error / 飞线 0 仍存在的电源脚语义错接」。
> **安全红线：原样 D 的 U6.7（VSS/VSSA）错接 +3V3，严禁投板或上电。** 本案例仅用于设计方法核验。

## 1. 公开仓入口

| 类型 | 路径 |
|---|---|
| 原生工程（只读复现轮） | [BoardCraft_D_Codex.eprj3](repro_codex/BoardCraft_D_Codex/BoardCraft_D_Codex.eprj3)（含 `sch/Main/P1.esch2`、`pcb/PCB1.epcb2`） |
| U6 接地修正副本 | [BoardCraft_D_U6_GND.eprj3](repro_codex/U6_GND/BoardCraft_D_U6_GND/BoardCraft_D_U6_GND.eprj3) |
| 错网定位证据 | [geometry.json](repro_codex/evidence/geometry.json)（`pin_net_conflict: [["U6.7","VSS/VSSA","+3V3"]]`）、[原理图逐脚网表与 DRC](evidence/原理图_逐脚网表与DRC.json) |
| 重画与最终验收 | [例子D_最终验收证据.json](evidence/例子D_最终验收证据.json)、[原理图_逐脚网表与DRC.json](evidence/原理图_逐脚网表与DRC.json)、[stage3/final_netmatch.json](evidence/stage3/final_netmatch.json)、[stage3/final_pcb_verify.json](evidence/stage3/final_pcb_verify.json) |
| 规则映射 | [规则清单](../../profiles/catalog.json)、[规则—检查器映射](../../profiles/rule_check_map.json)、[86 条规则覆盖自检](../../tools/README.md) |

## 2. 可直接复现的命令（在仓库根目录执行）

依赖：Python 3.10+，`python -m pip install Pillow "shapely>=2,<3" scipy`。以下命令均已在公开仓实测通过（退出码 0）：

```sh
python -B tools/boardcraft.py check --coverage       # 86 条规则映射 + 9 条机械判据，OK
python -B tools/boardcraft.py check --list --mechanical  # 列出 9 条可机械判定规则及其 handoff 边界
python -B tools/electrical.py --check                # 复算 5 份电气报告，口径均为 HOLD，非生产放行
python -B tests/test_rule_map.py                     # 规则映射与 SHA 绑定自检
```

要直接查看错网结论，读取 [repro_codex/evidence/geometry.json](repro_codex/evidence/geometry.json) 的 `pin_net_conflict` 字段：`["U6.7", "VSS/VSSA", "+3V3"]`。该字段是离线解析已保存工程的结果，与 [例子D_最终验收证据.json](evidence/例子D_最终验收证据.json) 中「PCB 完整口径 DRC 0 / 飞线 0 仍继承该错误」共同构成反例。

## 3. 历史实证结论（对应证据文件，不追认为本次执行）

- 只读复现：原云端工程 78 器件 / 265 引脚项 / 45 网；`drcErrors:0` 系 `pcb_Drc.check` 第三参数=false（未开连通性检查），见 [PCB_统计与DRC.json](evidence/PCB_统计与DRC.json)。
- 反例核心：两轮工程均达到原理图 0 error、PCB DRC 0 组 0 条、飞线 0、逐脚有网网络一致，但**U6.7 仍错接 +3V3**；因此「A 类门禁全过」不能证明电路正确，见 [geometry.json](repro_codex/evidence/geometry.json) 与 [例子D_最终验收证据.json](evidence/例子D_最终验收证据.json)。
- 重画收尾：本地半离线工程 `BoardCraft_D_0_20mA_重制` 按原始坐标与网名重画（78 器件 / 175 导线 / 45 网络 / 37 NC、SCH-26 功能分框 14 个），PCB 完整口径 `check(true,false,true)` 下 **0 组 0 条、飞线 0、45 网络全连通**，并另出 U6_GND 修正版；详见 [例子D_最终验收证据.json](evidence/例子D_最终验收证据.json)。
- 原工程未修改，电路设计与原题权利归原权利人；来源见 [SOURCES.md](../../docs/SOURCES.md)。

## 4. 公开仓限制与完整复验

- `python tools/contest_audit.py review examples/D_0_20mA/repro_codex` 在公开仓返回退出码 1（`blocked`）：完整复现目录、32 帧分步 GIF 与录制工程快照移至本地归档，状态为 `NOT_EXECUTED`，不伪造 PASS。
- 恢复完整 298/298 单测与 14/14 主检查：将 `E:\BoardCraft-Local-Evidence-20261230\` 按原相对路径复制回仓后复验；见 [Phase 3 报告](../../docs/audit/phase3-report.md) 与 [本地归档说明](../../docs/audit/LOCAL_ARCHIVE.md)。
- 未验证：样机实测、SMT 装配、Gerber/制造规则核查、带载/温升/纹波/EMC；原样 D 严禁上电。
