# 例子 D · 0-20mA 电流输出板复现（嘉立创EDA初级考试）

> **状态：已完成复现核验（2026-12-14，ONLINE 会话）**。本例为云端考试工程的**只读复现与证据固化**：未修改原工程，通过 JLCEDA Pro 4.1.128 在线会话真实读取原理图/PCB、逐脚网表、DRC，并截取真实画布与 2D 预览，合成 4 帧 GIF。原电路归属以云端工程署名为准，不宣称原创。

## 目标

复现嘉立创EDA初级考试例子「孟庆瑶-10887693A-0-20mA 电流输出板」，按 BoardCraft 规则保留逐脚网表、DRC、布局/布线统计与真实 GIF 证据，作为第四个递进示例。

## 已知信息（来自工作区清单，已核实）

| 项 | 值 | 来源 |
|---|---|---|
| 工程友好名 | 孟庆瑶-10887693A-0-20mA 电流输出板 | `references/guidelines/source/schematic_samples_20261102/project_inventory.json` |
| 工程 UUID | `d4bf8e61a7ad4ea39ca9cc3be7bc13e2` | 同上 |
| teamUuid | `eaa822d2b15440c59c90489f4ca61fcf` | 同上 |
| 所在清单 | `project_inventory.json`（同一账号下还有空气质量监测板、三线制铂电阻测温、STM32F405/G474/L151 开发板、Zigbee 学习板、USB 简易电流表等考试板） | 同上 |
| 本地缓存 | 无（已查 `E:/LCEDA-Pro` 与 `%LOCALAPPDATA%/LCEDA-Pro`，无该 UUID 或名字的文件） | 2026-12-14 实测 |

## 本次复现实况（2026-12-14 22:11–22:25）

- 用户在桌面客户端登录后，`doctor` 显示桥接 `connected=true / versionMatch=true`，`mode query` 返回 **ONLINE**（此前为 HALF_OFFLINE，是打不开云端工程的直接原因）。
- 当前 `origin=user` 会话标题确认已切到目标工程。`dmt_Project.openProject(uuid)` 单次返回 `false`、带等待的重试调用超时；但工程实际已打开并加载完成，回读 `getReadyState(uuid) = ready`，`getCurrentProjectInfo()` 返回完整工程树。
- 工程树：`Board1` → 原理图 `Schematic1` / 图页 `P1`（uuid `565462c1f96662e8`）、PCB `PCB1`（uuid `4469ff72b22813a5`）、`Panel1`。
- 通过 `openDocument` + `waitForDocumentReady` + `activateDocument` 真实打开图页；通过 `getCurrentRenderedAreaImage` 截图；PCB 用 `openPcb2DPreview(tabId)` 打开 2D 预览后截图。
- **未改动原工程**：本轮只读取图元、网表、DRC 与渲染画面，没有创建/删除/移动任何图元，也没有调用 `save()`。

## 真实证据摘要

### 原理图 P1

| 项 | 结果 |
|---|---|
| 网表器件 | 78 |
| 引脚项 | 265 |
| 网络 | 45 |
| 关键网络 | GND 64 脚、+3V3 23 脚、+12V 12 脚、VBUS 11 脚、NRST 5 脚、USB_D+/USB_D- 各 3 脚 |
| 原理图 DRC | **0 error / 0 fatal / 1 warn**；warn 为 `ATTRMATCHCODE`，对象 `U3($1I42)`。严格模式布尔门禁因该 warn 返回 false，如实保留，未隐藏 |

证据：`evidence/原理图_逐脚网表与DRC.json`、`evidence/网表_JLCEDA.json`、`evidence/网表_Protel2.net`、`frames/原理图_P1_当前会话.png`。

### PCB1

| 项 | 结果 |
|---|---|
| 有效铜层 | 2（Top Layer / Bottom Layer；Inner1–Inner8 未启用） |
| 器件 | 78 |
| 铜层走线 | 401 段（Top 364 段 / 30,826.52 mil；Bottom 37 段 / 4,915.26 mil） |
| 过孔 | 73 |
| 铺铜 | 2 个 `Pour` + 2 个 `Poured` 填充 |
| 板框 | 1 个闭合 `Polyline`，layer 11（BOARD_OUTLINE） |
| PCB DRC | **0 violation**（`pcb_Drc.check(true,false,true)` 返回空数组） |

证据：`evidence/PCB_统计与DRC.json`、`frames/PCB_2D预览_当前会话.png`。原始读取快照：`evidence/raw_schematic.json`（511 KB）、`evidence/raw_pcb.json`（392 KB）。

### 动图

`复现全过程.gif`：4 帧 / 960×620 / 循环；帧序为标题卡 → 真实原理图 P1 画布 → 真实 PCB 2D 预览 → 核验结果卡。文字卡只复述上述已落盘证据，不伪造操作过程。生成脚本：`make_d_gif.py`。

## 交付清单

- [x] `frames/` 真实画布截图（原理图 + PCB 2D 预览）
- [x] `evidence/` 逐脚网表、原理图 DRC、PCB 统计与 DRC、原始读取快照
- [x] `复现全过程.gif` 真实截图合成 GIF
- [x] 验收表条目（目标验收表 G-18）与 `examples/README.md` 状态同步

## 复现命令摘要（同一版本 v4.1.128）

```bash
lceda-pro doctor
lceda-pro mode query                    # 必须 ONLINE
lceda-pro session list                  # 取 origin=user 的 alive 会话 ID
lceda-pro invoke --session <id> --code "return await eda.dmt_Project.getCurrentProjectInfo();"
lceda-pro invoke --session <id> --code "const t=await eda.dmt_EditorControl.openDocument('<pageUuid>'); await eda.dmt_EditorControl.waitForDocumentReady(t); return await eda.sch_Netlist.getNetlist('JLCEDA');"
lceda-pro invoke --session <id> --code "return await eda.pcb_Drc.check(true,false,true);"
```

注意事项：`openProject` 的 `false` / 超时不等于工程没打开，务必回读 `getReadyState(uuid)` 与会话标题确认；`getCurrentRenderedAreaImage` 必须传当前激活的 tabId；PCB 2D 预览要传 PCB 画布 tabId 而非 PCB UUID。

## 边界

- 本例为初级考试板**复现核验**，不是原创设计；原电路归属以云端工程署名与来源为准。
- 未做样机实测、SMT 装配核查、Gerber/制造规则核查、带载/温升/纹波/EMC 测试。
- 这是在线只读读取；没有本地 `eprj3`/`epro2` 工程快照可交付（云端工程无法直接落盘为文件夹工程），证据以 JSON + 截图 + 原始读取快照形式固化。
