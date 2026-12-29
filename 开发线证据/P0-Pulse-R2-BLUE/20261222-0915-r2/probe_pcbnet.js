const J=o=>JSON.parse(JSON.stringify(o));
const pcbs=await eda.dmt_Pcb.getAllPcbsInfo();
const T=await eda.dmt_EditorControl.openDocument(pcbs[0].uuid);
await eda.dmt_EditorControl.activateDocument(T);
await new Promise(r=>setTimeout(r,600));
const n=J(await eda.pcb_Net.getNetlist());
const s=typeof n==='string'?n:JSON.stringify(n);
return {type:typeof n,head:s.slice(0,700),len:s.length};
