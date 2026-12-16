const K=39.3701;
const P=(await eda.dmt_Pcb.getAllPcbsInfo()).find(p=>p.name==='PCB2')||(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
// 位号 -> [x_mm, y_mm, rotation, lock]
const POS={
 SCREW1:[3,67,0,true],SCREW2:[42,67,0,true],SCREW3:[3,3,0,true],SCREW4:[42,3,0,true],
 USB1:[3,5,0,true],USB2:[15,5,0,true],
 SW1:[32.5,67.5,0,true],SW2:[22.5,67.5,0,true],SW3:[12.5,67.5,0,true],
 P1:[22.5,63,0,true],H1:[3,35,270,true],U5:[22.5,35,0,false],U7:[38.5,35,270,false]
};
const comps=await eda.pcb_PrimitiveComponent.getAll();
const byDes={};for(const c of (comps||[])){const d=c.getState_Designator&&c.getState_Designator();if(d)byDes[d]=c;}
const log=[];
for(const [des,[xm,ym,rot,lock]] of Object.entries(POS)){
  const c=byDes[des];
  if(!c){log.push(des+':notfound');continue;}
  try{
    await eda.pcb_PrimitiveComponent.modify(c.getState_PrimitiveId(),{x:xm*K,y:ym*K,rotation:rot,primitiveLock:lock});
    log.push(des+':ok@'+xm+','+ym);
  }catch(e){log.push(des+':ERR '+String(e).slice(0,50));}
}
await eda.pcb_Document.save();
return {requested:Object.keys(POS).length,log,componentCount:(await eda.pcb_PrimitiveComponent.getAll()||[]).length};
