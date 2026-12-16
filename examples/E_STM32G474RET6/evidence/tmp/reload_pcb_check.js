const P=(await eda.dmt_Pcb.getAllPcbsInfo()).find(p=>p.name==='PCB2')||(await eda.dmt_Pcb.getAllPcbsInfo())[0];
await eda.pcb_Document.save();
// close and reopen the document tab to flush DRC cache
try{await eda.dmt_EditorControl.closeDocument(P.uuid);}catch(e){}
await new Promise(r=>setTimeout(r,1000));
const tab=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(tab);
await eda.dmt_EditorControl.waitForDocumentReady&&await eda.dmt_EditorControl.waitForDocumentReady(tab,30000);
await new Promise(r=>setTimeout(r,2000));
const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const groups=arr.map(g=>({name:g.name,count:(g.list||[]).reduce((a,s)=>a+(s.list||[]).length,0)}));
return {groups};
