const K=39.3701;
const lines=await eda.pcb_PrimitiveLine.getAll();
const targets=['b9c07e80d4af0634','5e88e1aca79064ac','19716279b207de05'];
return lines.filter(l=>targets.includes(l.getState_PrimitiveId())).map(l=>({
  id:l.getState_PrimitiveId(),net:l.getState_Net(),layer:l.getState_Layer(),
  x1:+(l.getState_StartX()/K).toFixed(2),y1:+(l.getState_StartY()/K).toFixed(2),
  x2:+(l.getState_EndX()/K).toFixed(2),y2:+(l.getState_EndY()/K).toFixed(2),w:l.getState_LineWidth()
}));
