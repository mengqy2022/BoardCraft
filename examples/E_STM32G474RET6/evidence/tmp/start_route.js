const P=(await eda.dmt_Pcb.getAllPcbsInfo()).find(p=>p.name==='PCB2')||(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
// 先算飞线
await eda.pcb_Document.startCalculatingRatline();
const ratBefore=(await eda.pcb_Document.getRatlines()).length;
const job=await eda.pcb_Document.startAutoRouting();
return {job,ratBefore};
