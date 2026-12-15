const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,700));
const out={};
// 1) 删除前 120 条走线
const ls=await eda.pcb_PrimitiveLine.getAll();
let n=0;
for(const l of ls){ if(n>=120) break; try{await eda.pcb_PrimitiveLine.delete(l.primitiveId);n++;}catch(e){} }
await new Promise(r=>setTimeout(r,1000));
out.deleted=n; out.leftLines=(await eda.pcb_PrimitiveLine.getAll()||[]).length;
// 2) 保存
try{ out.save=String(await eda.pcb_Document.save()); }catch(e){ out.save='ERR '+String(e).slice(0,150); }
await new Promise(r=>setTimeout(r,1500));
out.leftAfterSave=(await eda.pcb_PrimitiveLine.getAll()||[]).length;
return out;
