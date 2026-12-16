const ok=await eda.pcb_Document.clearRouting('all');
await eda.pcb_Document.save();
const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const errs=[];
for(const g of arr) for(const s of (g.list||[])) for(const e of (s.list||[]))
  errs.push(g.name+' | '+s.name+' | '+(e.obj1&&e.obj1.suffix||'')+' <> '+(e.obj2&&e.obj2.suffix||''));
return {cleared:ok,total:errs.length,errs:errs.slice(0,60)};
