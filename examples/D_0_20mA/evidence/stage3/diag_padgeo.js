const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const comps=await eda.pcb_PrimitiveComponent.getAll();
const out={};
const seen=new Set();
for(const c of comps){
  if(seen.has(c.designator)) continue; seen.add(c.designator);
  const ps=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  if(!ps||!ps.length) continue;
  const p=ps[0];
  out[c.designator]={keys:Object.keys(p), vals:JSON.parse(JSON.stringify(p))};
}
return out;
