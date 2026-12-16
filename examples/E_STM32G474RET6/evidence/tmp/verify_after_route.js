await eda.pcb_Document.save();
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,2500));
const rat=await eda.pcb_Document.getRatlines({limit:300});
const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const groups=arr.map(g=>({name:g.name,count:(g.list||[]).reduce((a,s)=>a+(s.list||[]).length,0)}));
const errs=[];
for(const g of arr) for(const s of (g.list||[])) for(const e of (s.list||[]))
  errs.push(g.name+' | '+s.name+' | '+(e.obj1&&e.obj1.suffix||'')+' <> '+(e.obj2&&e.obj2.suffix||''));
const lines=await eda.pcb_PrimitiveLine.getAll().catch(()=>[]);
const vias=await eda.pcb_PrimitiveVia.getAll().catch(()=>[]);
return {ratTotal:rat.total,ratItems:JSON.parse(JSON.stringify(rat.items)).slice(0,20),groups,errs:errs.slice(0,40),lines:lines.length,vias:vias.length};
