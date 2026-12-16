const ids=['c424d8336e00092d','ab9d96f3a06cbf89','7b1409c6b0f88705','5e483af0f0c5843a'];
const pads=await eda.pcb_PrimitivePad.getAll();
return pads.filter(p=>ids.includes(p.getState_PrimitiveId())).map(p=>({
  id:p.getState_PrimitiveId(),layer:p.getState_Layer(),x:p.getState_X(),y:p.getState_Y(),
  pad:p.getState_Pad(),hole:p.getState_Hole(),meta:p.getState_Metallization(),padType:p.getState_PadType()
}));
