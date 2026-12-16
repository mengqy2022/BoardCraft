const K=39.3701;
const pads=await eda.pcb_PrimitivePad.getAll();
const ids=['e53e40','e53e41','e54e40','e54e41','e1455','e1461','e1433'];
const found=pads.filter(p=>ids.some(id=>p.getState_PrimitiveId().endsWith(id))).map(p=>({
  id:p.getState_PrimitiveId(),num:p.getState_PadNumber(),net:p.getState_Net(),
  x:+(p.getState_X()/K).toFixed(2),y:+(p.getState_Y()/K).toFixed(2),
  pad:p.getState_Pad(),hole:p.getState_Hole(),special:p.getState_SpecialPad&&p.getState_SpecialPad()
}));
return found;
