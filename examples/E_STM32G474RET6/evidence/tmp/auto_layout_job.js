const P=(await eda.dmt_Pcb.getAllPcbsInfo()).find(p=>p.name==='PCB2')||(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
// 先锁定已定位器件（防止自动布局移动）——已锁定的不会再锁
const job=await eda.pcb_Document.startAutoLayout();
return {job};
