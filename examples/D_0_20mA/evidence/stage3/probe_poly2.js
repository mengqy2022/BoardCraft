const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,900));
const ps=(await eda.pcb_PrimitivePolyline.getAll())||[];
return ps.map(p=>({layer:p.layer,lineWidth:p.lineWidth,net:p.net,
  polygon:JSON.parse(JSON.stringify(p.polygon)),
  polyType:typeof p.polygon, polyKeys:Object.keys(p.polygon||{})}));
