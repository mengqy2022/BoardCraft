const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const summary=[];
for(const g of arr){
  const subs=[];
  for(const s of (g.list||[])){
    const samples=[];
    for(const e of (s.list||[]).slice(0,3)) samples.push((e.errorObjType||'')+' '+(e.obj1&&e.obj1.suffix||'')+' vs '+(e.obj2&&e.obj2.suffix||''));
    subs.push({name:s.name,count:(s.list||[]).length,samples:samples});
  }
  summary.push({name:g.name,count:(g.list||[]).length,sub:subs});
}
return {groups:arr.length,summary};
