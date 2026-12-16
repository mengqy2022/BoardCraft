const P=(await eda.dmt_Pcb.getAllPcbsInfo()).find(p=>p.name==='PCB2')||(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
// 清旧板框
for(const o of (await eda.pcb_PrimitivePolyline.getAll()||[])){ try{ if(o.getState_Layer()===11) await eda.pcb_PrimitivePolyline.delete(o.getState_PrimitiveId()); }catch(e){} }
await new Promise(r=>setTimeout(r,400));
const W=45*39.3701, H=70*39.3701, R=3*39.3701;
// 左上角(0,H)，使左下角为原点(0,0)；圆角R3
const polygon=eda.pcb_MathPolygon.createPolygon(['R',0,H,W,H,0,R]);
if(!polygon) throw new Error('polygon undefined');
const outline=await eda.pcb_PrimitivePolyline.create('',11,polygon,10,true);
await eda.pcb_Document.save();
return {created:!!outline,id:outline?outline.getState_PrimitiveId():null,layer:outline?outline.getState_Layer():null,lineWidth:outline?outline.getState_LineWidth():null,locked:outline?outline.getState_PrimitiveLock():null,source:polygon.getSource(),W,H,R};
