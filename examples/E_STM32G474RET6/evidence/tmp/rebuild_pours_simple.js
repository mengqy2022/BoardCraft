const K=39.3701;
const old=await eda.pcb_PrimitivePour.getAll();
if(old&&old.length) await eda.pcb_PrimitivePour.delete(old.map(p=>p.getState_PrimitiveId()));
const inset=0.5;
const x0=inset*K,y0=inset*K,w=(45-2*inset)*K,h=(70-2*inset)*K;
for(const [net,layer,name] of [['GND',1,'GND_TOP'],['GND',2,'GND_BOTTOM']]){
  const poly=eda.pcb_MathPolygon.createPolygon(['R',x0,y0,w,h,0,0]);
  const p=await eda.pcb_PrimitivePour.create(net,layer,poly,'solid',true,name,1,10,false);
}
await eda.pcb_Document.save();
const poured=await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
return {pours:(await eda.pcb_PrimitivePour.getAll()).length,pouredCount:poured.length};
