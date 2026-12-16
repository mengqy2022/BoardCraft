const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,1500));
const drc=await eda.sch_Drc.check(true,false,true);
const byRule={};for(const g of (drc||[]))byRule[g.rule]=(byRule[g.rule]||0)+1;
const wires=await eda.sch_PrimitiveWire.getAll();
return {byRule,total:(drc||[]).length,wireCount:(wires||[]).length};
