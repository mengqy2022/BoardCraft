# 例子 D · 0-20mA 电流输出板复现（嘉立创EDA初级考试）

> **状态：待复现（在线工程访问受阻）**。本文件先固化已知信息与复现方案，避免重复劳动；真实原理图/PCB/DRC/GIF 待在线会话可用后补齐，未验证项不宣称通过。

## 目标

复现嘉立创EDA初级考试例子「孟庆瑶-10887693A-0-20mA 电流输出板」，按 BoardCraft 规则保留逐脚网表、DRC、布局布线与真实 GIF 证据，作为第四个递进示例。

## 已知信息（来自工作区清单，已核实）

| 项 | 值 | 来源 |
|---|---|---|
| 工程友好名 | 孟庆瑶-10887693A-0-20mA 电流输出板 | `references/guidelines/source/schematic_samples_20261102/project_inventory.json` |
| 工程 UUID | `d4bf8e61a7ad4ea39ca9cc3be7bc13e2` | 同上 |
| teamUuid | `eaa822d2b15440c59c90489f4ca61fcf` | 同上 |
| 所在清单 | `project_inventory.json`（同一账号下还有空气质量监测板、三线制铂电阻测温、STM32F405/G474/L151 开发板、Zigbee 学习板、USB 简易电流表等考试板） | 同上 |
| 本地缓存 | 无（已查 `E:/LCEDA-Pro` 与 `%LOCALAPPDATA%/LCEDA-Pro`，无该 UUID 或名字的文件） | 2026-12-14 实测 |

## 当前障碍（真实记录）

- 当前 EDA CLI 桥接模式为 `HALF_OFFLINE`；`eda.dmt_Project.openProject('d4bf8e61…')` 返回 `false`，`getReadyState()` = `notLoaded`。
- 切到 `OFFLINE` 模式重试仍返回 `false`。
- CLI 文档明确：`ONLINE` 模式不能被切换（既不能作为目标，也不能在在线状态下切走）；且当前所有 `origin=user` 会话均为 `closed`，没有在线窗口可供附着。
- 结论：**半离线/离线 CLI 无法读取该云端工程**；`epro2`/本地缓存也没有该工程。这是环境与工程归属限制，不是执行疏漏。

## 复现方案（待用户配合后执行）

1. **你手动在桌面嘉立创EDA专业版打开该云端工程**（账号已登录，工程在「我的工程」里搜索 `0-20mA` 或 UUID 尾号 `d4bf8e61`），保持窗口打开。
2. 我通过 `lceda-pro session list` 找到该 `origin=user` 的 alive 会话，`invoke` 附着。
3. 读取工程树（原理图页/PCB/网表），逐脚核对，按 BoardCraft 规则补 DRC、布局布线证据。
4. 每步真实画布截图（`getCurrentRenderedAreaImage`；PCB 用 `openPcb2DPreview(tabId)` 拿 2D 预览），合成 GIF，写证据与验收条目。
5. 若该工程可导出 `epro2`/`eprj3` 到本地，则复制到本目录 `frames/` 与工程快照留痕。

## 已具备的能力（复现时可直接用）

- 板框必须 `pcb_PrimitivePolyline` 画在 layer 11（BOARD_OUTLINE），否则布线引擎读不到（例子 B 的根因）。
- 自动布线用极速引擎 `startAutoRouting({optimization:2, engineConfig:{...}})` + `getAutoJobStatus` 轮询；`pcb_Drc.check(true,false,true)` 才是正确签名。
- 2D 预览截图：`openPcb2DPreview(tabId)`（必须传 tabId）→ `waitForDocumentReady` → `activateDocument` → 延迟 → `getCurrentRenderedAreaImage(previewTabId)`。

## 交付清单（待补齐）

- [ ] `frames/` 真实画布截图（原理图 + PCB 2D 预览）
- [ ] `evidence/` 逐脚网表、DRC、工程快照
- [ ] `全过程录制.gif` 或类似演示 GIF
- [ ] 验收表条目（目标验收表新增对应 G 项）

## 边界

本例为初级考试板复现，不是原创设计；原电路归属以云端工程署名与来源为准，复现时如实记录，不宣称原创。未做样机实测/制造核查。
