const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const lines=await eda.pcb_PrimitiveLine.getAll();
const l0=lines.find(l=>l.net==='$1N19')||lines[0];
return {keys:Object.keys(l0), one:l0, second:lines[1], count:lines.length};
