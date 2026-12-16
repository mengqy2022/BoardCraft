await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
await eda.pcb_Document.save();
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,3000));
const rat=await eda.pcb_Document.getRatlines({limit:500});
const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const groups=arr.map(g=>({name:g.name,count:(g.list||[]).reduce((a,s)=>a+(s.list||[]).length,0)}));
return {ratTotal:rat.total,ratNets:[...new Set(JSON.parse(JSON.stringify(rat.items)).map(r=>r.net))],groups};
