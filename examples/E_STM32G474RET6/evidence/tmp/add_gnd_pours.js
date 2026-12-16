const K=39.3701;
// Board: 45mm x 70mm, origin bottom-left; inset pour by 0.3mm to respect outline clearance
const inset=0.4;
const x0=inset*K, y0=inset*K, w=(45-2*inset)*K, h=(70-2*inset)*K;
const results=[];
// remove existing pours first
try{const old=await eda.pcb_PrimitivePour.getAll(); if(old&&old.length) await eda.pcb_PrimitivePour.delete(old.map(p=>p.getState_PrimitiveId()));}catch(e){}
for(const [net,layer,name] of [['GND',1,'GND_TOP'],['GND',2,'GND_BOTTOM']]){
  const poly=eda.pcb_MathPolygon.createPolygon(['R',x0,y0,w,h,0,3*K-inset*K]);
  const pour=await eda.pcb_PrimitivePour.create(net,layer,poly,'solid',false,name,1,10,false);
  results.push({name,layer,id:pour.getState_PrimitiveId(),net:pour.getState_Net()});
}
await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
await eda.pcb_Document.save();
return results;
