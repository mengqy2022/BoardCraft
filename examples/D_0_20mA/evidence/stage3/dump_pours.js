const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,800));
const pours=await eda.pcb_PrimitivePour.getAll();
return (pours||[]).map(p=>({
  net:p.net, layer:p.layer, name:p.pourName, lw:p.lineWidth,
  fill:p.pourFillMethod, prio:p.pourPriority, silos:p.preserveSilos,
  complex:JSON.parse(JSON.stringify(p.complexPolygon||null))
}));
