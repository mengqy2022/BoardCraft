// headless 会话刚打开时文档 API 返回 undefined，必须轮询就绪并激活文档，
// 否则业务脚本里的 getAllPcbsInfo()[0] 会直接 TypeError（首检失败根因）。
const sleep = ms => new Promise(r => setTimeout(r, ms));
const ui = eda.dmt_EditorControl;
let pages, pcbs;
for (let i = 0; i < 20; i++) {
  pages = await eda.dmt_Schematic.getAllSchematicPagesInfo();
  if (pages && pages.length) break;
  await sleep(500);
}
for (let i = 0; i < 20; i++) {
  pcbs = await eda.dmt_Pcb.getAllPcbsInfo();
  if (pcbs && pcbs.length) break;
  await sleep(500);
}
if (!(pages && pages.length) || !(pcbs && pcbs.length))
  return { ok: false, reason: 'documents not ready after polling' };
const st = await ui.openDocument(pages[0].uuid);
await Promise.race([ui.waitForDocumentReady(pages[0].uuid), sleep(2500)]);
await ui.activateDocument(st);
const pt = await ui.openDocument(pcbs[0].uuid);
await Promise.race([ui.waitForDocumentReady(pcbs[0].uuid), sleep(2500)]);
await ui.activateDocument(pt);
return { ok: true, sch_uuid: pages[0].uuid, pcb_uuid: pcbs[0].uuid };
