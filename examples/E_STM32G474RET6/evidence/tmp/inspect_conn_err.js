const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const out=[];
for(const g of arr) if(g.name==='Connection Error') for(const s of (g.list||[])) for(const e of (s.list||[])){
  const ex=e.explanation&&e.explanation.errData;
  out.push({net:s.name,suf:e.obj1&&e.obj1.suffix,type:e.errorObjType,id:ex&&ex.obj1,pos:ex&&ex.position});
}
return out;
