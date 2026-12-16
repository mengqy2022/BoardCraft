const P=(await eda.dmt_Pcb.getAllPcbsInfo()).find(p=>p.name==='PCB2')||(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const comps=await eda.pcb_PrimitiveComponent.getAll();
// 采样几个器件坐标
const sample=(comps||[]).slice(0,8).map(c=>({des:c.getState_Designator(),x:c.getState_X(),y:c.getState_Y(),rot:c.getState_Rotation(),layer:c.getState_Layer()}));
const polys=await eda.pcb_PrimitivePolyline.getAll();
const lines=await eda.pcb_PrimitiveLine.getAll();
const layer11=[...(polys||[]),...(lines||[])].filter(o=>o.getState_Layer&&o.getState_Layer()===11);
return {components:comps?comps.length:0,sample,polylines:polys?polys.length:0,lines:lines?lines.length:0,layer11:layer11.length};
