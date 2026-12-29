const J = o => JSON.parse(JSON.stringify(o));
const pcbs = await eda.dmt_Pcb.getAllPcbsInfo();
const P = pcbs[0];
const T = await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(T);
await new Promise(r => setTimeout(r, 900));
const rebuilt = await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
await new Promise(r => setTimeout(r, 800));
const drc = J(await eda.pcb_Drc.check(true, false, true));
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r => setTimeout(r, 400));
const ratRaw = J(await eda.pcb_Document.getRatlines({ limit: 1000 }));
const lines = J(await eda.pcb_PrimitiveLine.getAll());
const vias = J(await eda.pcb_PrimitiveVia.getAll());
const pours = J(await eda.pcb_PrimitivePour.getAll());
const saved = await eda.pcb_Document.save();
await new Promise(r => setTimeout(r, 900));
return {
  pcb_uuid: P.uuid, rebuilt, saved: String(saved), drc,
  rat: { total: ratRaw.total, listed: ratRaw.items ? ratRaw.items.length : 0 },
  counts: { lines: lines.length, vias: vias.length, pours: pours.length },
  ok: Array.isArray(drc) && drc.length === 0 && ratRaw.total === 0
};
