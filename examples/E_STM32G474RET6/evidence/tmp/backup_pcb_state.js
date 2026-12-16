const K=39.3701;
const comps=await eda.pcb_PrimitiveComponent.getAll();
const pads=await eda.pcb_PrimitivePad.getAll();
const lines=await eda.pcb_PrimitiveLine.getAll();
const vias=await eda.pcb_PrimitiveVia.getAll();
const pours=await eda.pcb_PrimitivePour.getAll();
const backup={
  components:comps.map(c=>({des:c.designator,x:c.x,y:c.y,rot:c.rotation,lock:(()=>{try{return c.getState_PrimitiveLock();}catch(e){return null;}})(),pid:c.getState_PrimitiveId()})),
  standalonePads:pads.filter(p=>{let par=null;try{par=p.getState_ParentComponentPrimitiveId&&p.getState_ParentComponentPrimitiveId();}catch(e){} return !par;}).map(p=>({id:p.getState_PrimitiveId(),net:p.getState_Net(),x:p.getState_X(),y:p.getState_Y(),hole:p.getState_Hole(),pad:p.getState_Pad(),lock:p.getState_PrimitiveLock()})),
  counts:{components:comps.length,pads:pads.length,lines:lines.length,vias:vias.length,pours:pours.length}
};
return backup;
