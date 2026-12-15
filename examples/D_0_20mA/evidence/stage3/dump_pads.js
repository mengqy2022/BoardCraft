const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const comps=await eda.pcb_PrimitiveComponent.getAll();
const out=[];
for(const c of comps){
  const pins=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  for(const p of (pins||[])){
    out.push({des:c.designator, uid:c.uniqueId, pad:p.padNumber, net:p.net||'', x:p.x, y:p.y, layer:p.layer});
  }
}
return out;
