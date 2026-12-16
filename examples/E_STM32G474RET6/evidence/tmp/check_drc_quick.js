const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const errs=[];
for(const g of arr) for(const s of (g.list||[])) for(const e of (s.list||[]))
  errs.push(g.name+' | '+s.name+' | '+(e.obj1&&e.obj1.suffix||'')+' <> '+(e.obj2&&e.obj2.suffix||''));
const screwErrs=errs.filter(e=>/SCREW/.test(e));
return {total:errs.length,screwErrs,allGroups:arr.map(g=>({n:g.name,c:(g.list||[]).reduce((a,s)=>a+(s.list||[]).length,0)}))};
