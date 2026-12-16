const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const out=[];
for(const g of arr) if(g.name==='Clearance Error') for(const s of (g.list||[])) for(const e of (s.list||[])){
  if(/Slot Region/.test(s.name)) out.push(e.explanation&&e.explanation.errData);
}
return out.slice(0,3);
