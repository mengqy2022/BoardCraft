// inspect the slot error layerIds from raw data
const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const out=[];
for(const g of arr) if(g.name==='Clearance Error') for(const s of (g.list||[])) for(const e of (s.list||[])){
  const ex=e.explanation&&e.explanation.errData;
  out.push({sub:s.name,layers:ex&&ex.layerIds,minD:ex&&ex.minDistance});
}
return out;
