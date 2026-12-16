const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const out=[];
for(const g of arr) for(const s of (g.list||[])) for(const e of (s.list||[])){
  if(/Board Outline to SMD Pad/.test(s.name)) out.push(e.explanation);
}
return out;
