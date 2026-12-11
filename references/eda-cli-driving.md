# 嘉立创EDA CLI 画布级驱动（赛事增量）

来源：赛事期间真实工程经验（2026-12-08），首次沉淀于本作品。适用：嘉立创EDA 专业版 v4.1.70+ 与 easyeda-cli skill。

## 会话与窗口

- 用 `session list` 区分来源：`origin:user` 是用户已打开的窗口，`origin:cli` 是 CLI 启动的窗口。只在自己的 CLI 会话里操作；不要 close/abort 用户窗口。
- `session close` 必须带 `--destroy`，否则 CLI 打开的可见窗口残留并占用 renderer。
- 大脚本用 `invoke --code-file <path>`；`--code` 有 32KB 命令行上限。
- API 名不靠记忆：用 `lceda-pro doc api --search <词>` 找类，再 `doc api --class-name <类> --method-name <方法>` 查签名。已实测 `getCurrentDocUuid` 之类并不存在，凭记忆调用会 EXECUTION_ERROR。

## 打开目标图页（写入前必做）

必须先打开并激活目标图页，否则写入不渲染到画布：

```
tabId = await eda.dmt_EditorControl.openDocument(pageUuid)
await eda.dmt_EditorControl.waitForDocumentReady(pageUuid)
await eda.dmt_EditorControl.activateDocument(tabId)
```

判据：写入前确认当前焦点图页 UUID 正确；写完读回对象与网表核对。

## 画元件与连线

- 用画布级 `eda.sch_PrimitiveComponent.create(device, x, y, ...)` 与 `eda.sch_PrimitiveWire.create([x1,y1,x2,y2,...], net)`；不要用 Source 层 API（`sch_SourcePrimitiveComponent.add`），否则画布不显示结果。
- 网名即连接：同名导线自动同网，不需要 NetFlag/NetPort 端点。端点过密（间距 10–20）会让不同网络的 flag 符号重叠，触发 GLOBALNETSHORTED。
- 网格约束：端点必须落在 10 网格上，否则 `create failed!` / NETOBJECTONGRID。若器件引脚 y 是 5 结尾，引线须纯水平到引脚 y，不能斜拉到整十坐标。
- 导线自动合并：不同网名端点太近会被合并成一个 WIRE 组、网名互相覆盖，导致 SWCLK/UART1_RX/USB_DM 等网名丢失。判据：连线后逐条核查关键网名清单齐全。
- 移动器件后引脚坐标整体偏移，对应连线端点必须重读重连。
- Y 轴方向：原理图 y 越大越靠视觉上方。放功能框与标题时 topLeftY 用区域 y 最大端，标题 y 略小于框顶；按"y 小=顶部"直觉放会全错位。

## DRC 与证据导出

- 跑 DRC：`await eda.sch_Drc.check(true, false, true)`；跑前 `await eda.sch_Document.waitForAllDocsConsistent()`。
- 画布截图用 `dmt_EditorControl.getCurrentRenderedAreaImage(tabId)` 返回 PNG Blob → arrayBuffer → base64 → 本地解码。这能绕开多屏与窗口遮挡：本机双屏时窗口只占显示器一小块，直接截屏不可用。
- 缩放框住全部图元：`dmt_EditorControl.zoomToAllPrimitives(tabId)`。

## 新建图页的坑（实测）

`dmt_Schematic.getCurrentSchematicAllSchematicPagesInfo()` 返回的是"当前原理图"的页，不是刚 `createSchematic()` 新建原理图的页。新建后若用它 openDocument，会把内容误画到成果页。正确做法：

```
schUuid = await eda.dmt_Schematic.createSchematic()
await eda.dmt_Project.waitForReady()
pages = await eda.dmt_Schematic.getAllSchematicPagesInfo()
mine = pages.find(p => p.parentSchematicUuid === schUuid)   // 按 parent 精确取新页
pageUuid = mine.uuid
```

误画后的撤销：按坐标识别误加的元件与导线，`sch_PrimitiveComponent.delete(ids)` / `sch_PrimitiveWire.delete(ids)` 删除；复核数量恢复、重跑 DRC 回到原状态、导出截图目视确认；临时原理图用 `deleteSchematic` 清除。

## 未验证项

本版只覆盖原理图实战。PCB 布局布线、阻抗、SI/PI、制造规则与样机实测不在本参考范围，遇到时明确标注未验证并转专项资料。
