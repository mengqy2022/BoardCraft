const P=(await eda.dmt_Pcb.getAllPcbsInfo()).find(p=>p.name==='PCB2')||(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
// 清除所有布线重来
await eda.pcb_Document.clearRouting();
await new Promise(r=>setTimeout(r,1000));
const job=await eda.pcb_Document.startAutoRouting();
return {job};
