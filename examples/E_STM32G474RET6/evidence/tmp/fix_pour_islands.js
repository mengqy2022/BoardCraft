const K=39.3701;
const pours=await eda.pcb_PrimitivePour.getAll();
for(const p of pours){
  try{ await eda.pcb_PrimitivePour.modify(p.getState_PrimitiveId(),{preserveSilos:false}); }catch(e){}
}
await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
await eda.pcb_Document.save();
const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
return arr.map(g=>({name:g.name,count:(g.list||[]).reduce((a,s)=>a+(s.list||[]).length,0)}));
