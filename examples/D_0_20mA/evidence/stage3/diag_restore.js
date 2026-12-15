const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,800));
const lines=await eda.pcb_PrimitiveLine.getAll();
const key=(l)=>[l.net,l.layer,l.startX,l.startY,l.endX,l.endY,l.lineWidth].map(v=>(typeof v==='number'?v.toFixed(3):v)).join('|');
const polys=await eda.pcb_PrimitivePolyline.getAll();
return {
  n:(lines||[]).length,
  polys:(polys||[]).map(p=>({id:p.primitiveId,layer:p.layer,w:p.lineWidth,poly:JSON.parse(JSON.stringify(p.polygon||null))})),
  keys:(lines||[]).map(key)
};
