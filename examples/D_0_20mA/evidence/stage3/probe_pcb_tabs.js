const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,800));
const previewTab=await eda.dmt_EditorControl.openPcb2DPreview(TAB);
return {TAB:TAB, previewTab:previewTab, pcb:{uuid:P.uuid,name:P.name}};
