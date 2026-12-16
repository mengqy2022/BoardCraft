const K=39.3701;
const lines=await eda.pcb_PrimitiveLine.getAll();
const targets=['e1455','e1461','e1433','e1434','e1560'];
const out=[];
for(const l of lines){
  const id=l.getState_PrimitiveId&&l.getState_PrimitiveId()||l.primitiveId||'';
  if(targets.some(t=>id.endsWith(t))){
    let pts=null;
    try{pts=l.getState_PointArray&&l.getState_PointArray();}catch(e){}
    try{pts=pts||l.getState_Points&&l.getState_Points();}catch(e){}
    out.push({id,net:l.getState_Net&&l.getState_Net(),layer:l.getState_Layer&&l.getState_Layer(),pts:JSON.stringify(pts)});
  }
}
return out;
