const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
// 关闭原理图标签页
try{ await eda.dmt_EditorControl.closeDocument(S.uuid); }catch(e){}
await new Promise(r=>setTimeout(r,800));
// 重新打开
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await eda.dmt_EditorControl.waitForDocumentReady(TAB);
await new Promise(r=>setTimeout(r,800));
const drc=await eda.sch_Drc.check(true,false,true);
const byRule={};for(const g of (drc||[]))byRule[g.rule]=(byRule[g.rule]||0)+1;
return {wires:(await eda.sch_PrimitiveWire.getAll()||[]).length,labels:(await eda.sch_PrimitiveAttribute.getAll()||[]).length,byRule,total:(drc||[]).length};
