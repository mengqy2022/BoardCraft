const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const r = await eda.sch_Drc.check(true,false,true);
const byRule={}, byType={};
const samples={};
for(const g of (r||[])){
  byRule[g.rule]=(byRule[g.rule]||0)+1;
  byType[g.type]=(byType[g.type]||0)+1;
  if(!samples[g.rule]) samples[g.rule]={type:g.type,net:g.net,msg:g.message||g.desc||''};
}
return {total:(r||[]).length,byRule,byType,samples};
