const comps=await eda.pcb_PrimitiveComponent.getAll();
const out=[];
for(const c of comps){ if(/^SCREW/.test(c.designator)){
  const pid=c.getState_PrimitiveId();
  let pads=[]; try{pads=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(pid);}catch(e){}
  let statePads=null; try{statePads=c.getState_Pads&&c.getState_Pads();}catch(e){}
  out.push({des:c.designator,pid,pinCount:pads.length,pins:pads.map(p=>({id:p.getState_PrimitiveId(),num:p.getState_PadNumber(),x:p.getState_X(),y:p.getState_Y(),layer:p.getState_Layer()})),statePadType:typeof statePads,statePadLen:statePads&&statePads.length});
}}
return out;
