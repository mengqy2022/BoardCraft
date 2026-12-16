const K=39.3701;
const comps=await eda.pcb_PrimitiveComponent.getAll();
const want=['R13','R15','R14','U4','D1','USB1'];
const out=[];
for(const c of comps.filter(x=>want.includes(x.designator))){
  const pid=c.getState_PrimitiveId();
  const pins=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(pid);
  out.push({des:c.designator, cx:+(c.x/K).toFixed(2),cy:+(c.y/K).toFixed(2),
    pins:pins.map(p=>({n:p.getState_PadNumber(),net:p.getState_Net(),x:+(p.getState_X()/K).toFixed(2),y:+(p.getState_Y()/K).toFixed(2)}))});
}
return out;
