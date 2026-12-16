const comps=await eda.pcb_PrimitiveComponent.getAll();
const K=39.3701;
const pos={};
for(const d of ['USB1','USB2','SW1','SW2','SW3','P1','H1','U5','U7','SCREW1','SCREW2','SCREW3','SCREW4']){
  const c=(comps||[]).find(x=>x.getState_Designator()===d);
  if(c) pos[d]={mm:[+(c.getState_X()/K).toFixed(1),+(c.getState_Y()/K).toFixed(1)],lock:c.getState_PrimitiveLock(),rot:c.getState_Rotation()};
}
return pos;
