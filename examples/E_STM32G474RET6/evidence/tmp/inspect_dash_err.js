const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const out=[];
for(const g of arr) for(const s of (g.list||[])) for(const e of (s.list||[])){
  if(g.name==='Clearance Error' && /Board Outline/.test(s.name)){
    out.push({sub:s.name,
      o1:e.obj1?{id:e.obj1.primitiveId,suf:e.obj1.suffix,type:e.errorObjType,keys:Object.keys(e.obj1)}:null,
      o2:e.obj2?{id:e.obj2.primitiveId,suf:e.obj2.suffix,x:e.obj2.x,y:e.obj2.y,net:e.obj2.net}:null,
      raw:JSON.stringify(e).slice(0,400)
    });
  }
}
return out;
