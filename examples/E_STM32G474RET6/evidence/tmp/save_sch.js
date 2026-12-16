const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await eda.sch_Document.save();
const txt=await eda.sch_Netlist.getNetlist('Protel2');
const drc=await eda.sch_Drc.check(true,false,true);
const byRule={},byType={};
for(const g of (drc||[])){ byRule[g.rule]=(byRule[g.rule]||0)+1; byType[g.type]=(byType[g.type]||0)+1; }
const comps=await eda.sch_PrimitiveComponent.getAll();
const reals=(comps||[]).filter(c=>{const t=c.getState_ComponentType&&String(c.getState_ComponentType());return !/port/i.test(t);});
return {saved:true,netlistLen:(txt||'').length,components:reals.length,ports:(comps||[]).length-reals.length,wires:(await eda.sch_PrimitiveWire.getAll()||[]).length,frames:(await eda.sch_PrimitiveRectangle.getAll()||[]).length,texts:(await eda.sch_PrimitiveText.getAll()||[]).length,drcTotal:(drc||[]).length,byRule,byType};
