const K=39.3701;
const comps=await eda.pcb_PrimitiveComponent.getAll();
const log=[];
for(const des of ['SCREW1','SCREW2','SCREW4']){
  const c=comps.find(x=>x.designator===des);
  if(!c){log.push(des+':notfound');continue;}
  const pid=c.getState_PrimitiveId();
  const pins=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(pid);
  const del=await eda.pcb_PrimitivePad.delete(pins.map(p=>p.getState_PrimitiveId()));
  const holeD=3.2*K;
  const pad=await eda.pcb_PrimitivePad.create(12,'1',c.getState_X(),c.getState_Y(),0,['ELLIPSE',holeD,holeD],'',['ROUND',holeD],0,0,0,false,0);
  await eda.pcb_PrimitivePad.modify(pad.getState_PrimitiveId(),{primitiveLock:true}).catch(()=>{});
  log.push(des+':del='+del+':newpad='+pad.getState_PrimitiveId());
}
await eda.pcb_Document.save();
return log;
