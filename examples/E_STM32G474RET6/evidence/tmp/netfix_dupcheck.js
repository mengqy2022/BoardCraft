const comps=await eda.pcb_PrimitiveComponent.getAll();
const dup=[];
for(const c of comps){
  const des=c.designator;
  const pins=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId());
  const cnt={};
  for(const p of (pins||[])){const n=p.getState_PadNumber(); cnt[n]=(cnt[n]||0)+1;}
  for(const [n,k] of Object.entries(cnt)) if(k>1) dup.push(des+'.'+n+' x'+k);
}
return dup;
