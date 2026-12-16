const K=39.3701;
// 1) delete the 4 wrong SMA components (and their pads)
const comps=await eda.pcb_PrimitiveComponent.getAll();
const screwIds=comps.filter(c=>/^SCREW/.test(c.designator)).map(c=>c.getState_PrimitiveId());
const del=await eda.pcb_PrimitiveComponent.delete(screwIds);
// 2) remove any leftover standalone NPTH pads from earlier attempts
const allPads=await eda.pcb_PrimitivePad.getAll();
const dup=allPads.filter(p=>p.getState_PrimitiveId()&&['c424d8336e00092d','ab9d96f3a06cbf89','7b1409c6b0f88705','5e483af0f0c5843a'].includes(p.getState_PrimitiveId())).map(p=>p.getState_PrimitiveId());
if(dup.length) await eda.pcb_PrimitivePad.delete(dup);
// 3) create 4 locked NPTH mounting-hole pads at exam coordinates
const POS=[['SCREW1',3,67],['SCREW2',42,67],['SCREW3',3,3],['SCREW4',42,3]];
const holeD=3.2*K;
const log=[];
for(const [des,xm,ym] of POS){
  const p=await eda.pcb_PrimitivePad.create(12,'1',xm*K,ym*K,0,['ELLIPSE',holeD,holeD],'',['ROUND',holeD],0,0,0,false,0);
  const pid=p.getState_PrimitiveId();
  await eda.pcb_PrimitivePad.modify(pid,{primitiveLock:true});
  log.push(des+':'+pid+'@'+xm+','+ym);
}
await eda.pcb_Document.save();
return {deleted:del,screwIds,created:log};
