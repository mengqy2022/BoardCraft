const K=39.3701;
// 1) move C8 away from U5 pins (from 18,40 to 13.5,40)
const comps=await eda.pcb_PrimitiveComponent.getAll();
const c8=comps.find(c=>c.designator==='C8');
if(c8){const pid=c8.getState_PrimitiveId();
  await eda.pcb_PrimitiveComponent.modify(pid,{x:13.5*K,y:40*K});
}
// 2) delete offending tracks crossing USB slots (GND covered by pour; EXT_BAT will re-route)
const ids=['522d7254bb83c281','4abe76eef39183a6','2716dfb2fe988d30','0313edd1428b3ee7','16d1db0f0a7e2c57','2c8d9a3ad2b120af','c2a4a16e696f91d7','a0806cc5df336d10'];
await eda.pcb_PrimitiveLine.delete(ids);
await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
await eda.pcb_Document.save();
const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const groups=arr.map(g=>({name:g.name,count:(g.list||[]).reduce((a,s)=>a+(s.list||[]).length,0)}));
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,2500));
const rat=await eda.pcb_Document.getRatlines({limit:500});
return {groups,ratTotal:rat.total,ratNets:[...new Set(JSON.parse(JSON.stringify(rat.items)).map(r=>r.net))]};
