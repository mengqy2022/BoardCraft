const K=39.3701;
const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const info=[];
for(const g of arr) if(g.name==='Clearance Error') for(const s of (g.list||[])) for(const e of (s.list||[])){
  if(/Slot Region/.test(s.name)){
    const ex=e.explanation&&e.explanation.errData;
    info.push({id:ex&&ex.obj1,minD:ex&&ex.minDistance,pos:ex&&ex.position,net:e.obj1&&e.obj1.suffix});
  }
}
const lines=await eda.pcb_PrimitiveLine.getAll();
return info.map(x=>{
  const l=lines.find(l=>l.getState_PrimitiveId()===x.id);
  return {...x,found:!!l,l:l?{net:l.getState_Net(),layer:l.getState_Layer(),x1:+(l.getState_StartX()/K).toFixed(2),y1:+(l.getState_StartY()/K).toFixed(2),x2:+(l.getState_EndX()/K).toFixed(2),y2:+(l.getState_EndY()/K).toFixed(2)}:null};
});
