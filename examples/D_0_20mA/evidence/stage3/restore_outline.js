// 仅还原板框（Board Outline）
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,800));
for(const x of (await eda.pcb_PrimitivePolyline.getAll())||[]) try{await eda.pcb_PrimitivePolyline.delete(x.primitiveId);}catch(e){}
const OUTLINE=['R',275,2123.5039,3543.3071,1968.5039,0,118.1102];
let ok=false,err='';
try{
  const poly=eda.pcb_MathPolygon.createPolygon(OUTLINE);
  const o=await eda.pcb_PrimitivePolyline.create('',11,poly,10,false);
  if(o){ if(o.done) await o.done(); ok=true; }
}catch(e){ err=String(e).slice(0,120); }
await new Promise(r=>setTimeout(r,1200));
return {ok,err,polys:(await eda.pcb_PrimitivePolyline.getAll()||[]).length,
        lines:(await eda.pcb_PrimitiveLine.getAll()||[]).length,
        vias:(await eda.pcb_PrimitiveVia.getAll()||[]).length};
