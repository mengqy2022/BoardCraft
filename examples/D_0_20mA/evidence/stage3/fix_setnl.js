const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const before=await eda.pcb_Drc.check(true,false,true);
const cnt=b=>{let n=0;for(const g of b){for(const it of (g.list||[])){n+=(it.list||[]).length;}}return n;};
const nl=await eda.pcb_Net.getNetlist();
let err=null;
try{ await eda.pcb_Net.setNetlist(nl); }catch(e){ err=String(e).slice(0,300); }
await new Promise(r=>setTimeout(r,2500));
const after=await eda.pcb_Drc.check(true,false,true);
const lines=await eda.pcb_PrimitiveLine.getAll();
const vias=await eda.pcb_PrimitiveVia.getAll();
return {err, beforeGroups:before.length, beforeItems:cnt(before), afterGroups:after.length, afterItems:cnt(after),
  lines:lines.length, vias:vias.length,
  afterDetail:JSON.stringify(after).slice(0,1500)};
