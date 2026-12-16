const comps=await eda.pcb_PrimitiveComponent.getAll();
const screwIds={};
for(const c of comps){ if(/^SCREW/.test(c.designator)) screwIds[c.getState_PrimitiveId()]=c.designator; }
const pads=await eda.pcb_PrimitivePad.getAll();
const leftovers=[];
for(const p of pads){
  const id=p.getState_PrimitiveId();
  let par=null; try{par=p.getState_ParentComponentPrimitiveId&&p.getState_ParentComponentPrimitiveId();}catch(e){}
  const x=p.getState_X(),y=p.getState_Y();
  // near screw positions
  const nearScrew=(x<250||x>1550)&&(y<250||y>2550);
  if(nearScrew) leftovers.push({id,layer:p.getState_Layer(),x:Math.round(x),y:Math.round(y),pad:p.getState_Pad(),hole:p.getState_Hole(),num:p.getState_PadNumber(),net:p.getState_Net(),par,parDes:screwIds[par]||null});
}
return {screwIds,leftovers};
