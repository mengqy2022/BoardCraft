const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const out=[];
for(const g of arr) if(g.name==='Netlist Error') for(const s of (g.list||[])) for(const e of (s.list||[]))
  out.push(JSON.stringify(e).slice(0,800));
return out;
