const P=(await eda.dmt_Pcb.getAllPcbsInfo()).find(p=>p.name==='PCB2')||(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,1500));
const rats=await eda.pcb_Document.getRatlines();
const arr=Array.isArray(rats)?rats:[];
return {count:arr.length,sample:JSON.parse(JSON.stringify(arr)).slice(0,8)};
