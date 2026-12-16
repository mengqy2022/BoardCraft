const K=39.3701;
const comps=await eda.pcb_PrimitiveComponent.getAll();
const want=['R13','R15','R14','U4','D1','R5','R6','R7','R8','R9','R10','R11','R12','D2','Q1','U3','C1','C2'];
return comps.filter(c=>want.includes(c.designator)).map(c=>({
  des:c.designator,xmm:+(c.x/K).toFixed(2),ymm:+(c.y/K).toFixed(2),rot:c.rotation,
  lock:(()=>{try{return c.getState_PrimitiveLock();}catch(e){return null;}})()
}));
