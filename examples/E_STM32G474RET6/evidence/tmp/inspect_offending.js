const K=39.3701;
// offending track IDs from DRC (short form)
const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const shortIds=[];
for(const g of arr) if(g.name==='Clearance Error') for(const s of (g.list||[])) for(const e of (s.list||[])){
  if(/Slot Region|SMD Pad to Track/.test(s.name)){
    const ex=e.explanation&&e.explanation.errData;
    if(ex&&ex.obj1) shortIds.push({id:ex.obj1,net:e.obj1&&e.obj1.suffix,sub:s.name,minD:ex.minDistance});
  }
}
const lines=await eda.pcb_PrimitiveLine.getAll();
const detail=shortIds.map(x=>{
  const l=lines.find(l=>l.getState_PrimitiveId()===x.id);
  if(!l) return {...x,found:false};
  return {...x,found:true,net2:l.getState_Net(),x1:+(l.getState_StartX()/K).toFixed(2),y1:+(l.getState_StartY()/K).toFixed(2),x2:+(l.getState_EndX()/K).toFixed(2),y2:+(l.getState_EndY()/K).toFixed(2)};
});
return detail;
