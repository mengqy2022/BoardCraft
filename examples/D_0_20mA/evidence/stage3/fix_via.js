const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const log=[];
for(const v of [[790.00,1590.00],[815.00,1795.00]]){
  try{ const o=await eda.pcb_PrimitiveVia.create('GND',v[0],v[1],12,24,0,null,null,false); log.push('via ('+v[0]+','+v[1]+') => '+(o?'ok':'null')); }
  catch(e){ log.push('VIAFAIL '+String(e).slice(0,120)); }
}
await new Promise(r=>setTimeout(r,2000));
try{ await eda.pcb_PrimitivePour.rebuildAllCopperRegions(); }catch(e){}
await new Promise(r=>setTimeout(r,2000));
const drc=await eda.pcb_Drc.check(true,false,true);
const det=[];
for(const g of drc){ for(const it of (g.list||[])){ for(const e of (it.list||[])){ const ed=(e.explanation||{}).errData||{};
  det.push({g:g.name,t:e.errorObjType,o1:ed.obj1Suffix||(e.obj1&&e.obj1.suffix)||'',o2:ed.obj2Suffix||(e.obj2&&e.obj2.suffix)||'',pos:ed.position}); } } }
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,2500));
const rl=await eda.pcb_Document.getRatlines();
const lines2=await eda.pcb_PrimitiveLine.getAll();
const vias2=await eda.pcb_PrimitiveVia.getAll();
return {log,lines:lines2.length,vias:vias2.length,drcGroups:drc.length,drcItems:det.length,det,
  rats:(rl&&rl.items||[]).map(r=>({net:r.net,s:[r.start.x,r.start.y],e:[r.end.x,r.end.y],len:r.length}))};
