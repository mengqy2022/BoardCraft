const K=39.3701;
const P=(await eda.dmt_Pcb.getAllPcbsInfo()).find(p=>p.name==='PCB2')||(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const comps=await eda.pcb_PrimitiveComponent.getAll();
for(const [des,xm,ym,rot] of [['U5',22.5,35,0],['U7',38.5,53.8,270]]){
  const c=(comps||[]).find(x=>x.getState_Designator()===des);
  if(c) await eda.pcb_PrimitiveComponent.modify(c.getState_PrimitiveId(),{x:xm*K,y:ym*K,rotation:rot});
}
await eda.pcb_Document.save();
const chk=await eda.pcb_PrimitiveComponent.getAll();
const out={};
for(const d of ['U5','U7']){const c=chk.find(x=>x.getState_Designator()===d);out[d]=c?[+(c.getState_X()/K).toFixed(1),+(c.getState_Y()/K).toFixed(1),c.getState_Rotation()]:null;}
return out;
