const comps=await eda.pcb_PrimitiveComponent.getAll();
const K=39.3701;
return comps.filter(c=>['SW1','SW2','SW3','H1','P1','USB1','USB2','U5','U7'].includes(c.designator)).map(c=>({
  des:c.designator, xmm:+(c.x/K).toFixed(2), ymm:+(c.y/K).toFixed(2), rot:c.rotation,
  locked:(()=>{try{return c.getState_PrimitiveLock();}catch(e){return null;}})()
}));
