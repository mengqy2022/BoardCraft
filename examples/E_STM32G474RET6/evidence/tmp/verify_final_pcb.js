const P=(await eda.dmt_Pcb.getAllPcbsInfo()).find(p=>p.name==='PCB2')||(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await eda.pcb_Document.save();
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,2500));
const rat=await eda.pcb_Document.getRatlines({limit:200});
const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const groups=[];
for(const g of arr){ let c=0; for(const s of (g.list||[])) c+=(s.list||[]).length; groups.push({name:g.name,count:c}); }
const lines=await eda.pcb_PrimitiveLine.getAll();
const vias=await eda.pcb_PrimitiveVia.getAll();
return {ratTotal:rat&&rat.total,drcGroups:groups,drcGroupCount:arr.length,lines:lines?lines.length:0,vias:vias?vias.length:0};
