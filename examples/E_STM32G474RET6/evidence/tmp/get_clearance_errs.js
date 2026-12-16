const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const out=[];
for(const g of arr) if(g.name==='Clearance Error') for(const s of (g.list||[])) for(const e of (s.list||[]))
  out.push({sub:s.name,o1:e.obj1&&e.obj1.suffix,o2:e.obj2&&e.obj2.suffix,explain:e.explanation&&e.explanation.param});
return out;
