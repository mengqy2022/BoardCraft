const K=39.3701;
const comps=await eda.pcb_PrimitiveComponent.getAll();
const MOVES=[['R13',30,48],['R14',19,44],['D1',22,2]];
const log=[];
for(const [des,xm,ym] of MOVES){
  const c=comps.find(x=>x.designator===des);
  if(!c){log.push(des+':notfound');continue;}
  const pid=c.getState_PrimitiveId();
  const wasLock=c.getState_PrimitiveLock();
  if(wasLock) await eda.pcb_PrimitiveComponent.modify(pid,{primitiveLock:false});
  await eda.pcb_PrimitiveComponent.modify(pid,{x:xm*K,y:ym*K});
  if(wasLock) await eda.pcb_PrimitiveComponent.modify(pid,{primitiveLock:true});
  log.push(des+':'+xm+','+ym);
}
await eda.pcb_Document.save();
const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const clr=[];
for(const g of arr) if(g.name==='Clearance Error') for(const s of (g.list||[])) for(const e of (s.list||[]))
  clr.push(s.name+' | '+(e.obj1&&e.obj1.suffix||'')+' <> '+(e.obj2&&e.obj2.suffix||''));
return {moves:log,clearance:clr};
