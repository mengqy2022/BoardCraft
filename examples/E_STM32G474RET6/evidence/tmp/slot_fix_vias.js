const K=39.3701;
// Add stitching GND vias near each USB shell GND pad (just outside slot, at pad-top side y~7.4mm),
// then delete the slot-crossing GND tracks. Pour on both layers + via keeps GND connected.
const gndTracks=[
  {id:'699ef03fe31c80a4',x:26.8,y:7.6},
  {id:'f6bad4cf887c1f93',x:33.2,y:7.6},
  {id:'68eee07bf6f4fbc7',x:11.8,y:7.6},
  {id:'876f97691599e963',x:18.2,y:7.6}
];
const log=[];
for(const t of gndTracks){
  const via=await eda.pcb_PrimitiveVia.create('GND',t.x*K,t.y*K,12,24,2).catch(e=>null);
  log.push({x:t.x,y:t.y,via:via?via.getState_PrimitiveId():'failed'});
}
await eda.pcb_PrimitiveLine.delete(gndTracks.map(t=>t.id));
await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
await eda.pcb_Document.save();
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,2500));
const rat=await eda.pcb_Document.getRatlines({limit:500});
const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
return {log,ratTotal:rat.total,ratNets:[...new Set(JSON.parse(JSON.stringify(rat.items)).map(r=>r.net))],groups:arr.map(g=>({n:g.name,c:(g.list||[]).reduce((a,s)=>a+(s.list||[]).length,0)}))};
