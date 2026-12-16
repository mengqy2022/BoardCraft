const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cur=await eda.dmt_Project.getCurrentProjectInfo();
const ident={projectId:cur.uuid,schematicName:'Schematic2',pageName:'P1'};
// 补NC
const drc0=await eda.sch_Drc.check(true,false,true);
let nc=0;
for(const g of (drc0||[]).filter(g=>g.rule==='CHECKFLOATPIN')) for(const p of (g.primitives||[])){
  const pid=p.primitiveId,compId=pid.replace(/-e\d+$/,'');
  try{const r=await eda.sch_SourcePin.setNoConnect({...ident,primitiveId:compId,pinId:pid,noConnect:true});if(r&&r.ok)nc++;}catch(e){}
}
await eda.sch_Document.save();
await new Promise(r=>setTimeout(r,1200));
const txt=await eda.sch_Netlist.getNetlist('Protel2');
const drc=await eda.sch_Drc.check(true,false,true);
const errors=(drc||[]).filter(g=>g.type==='error'||g.type==='fatalError');
const byRule={},byType={};for(const g of (drc||[])){byRule[g.rule]=(byRule[g.rule]||0)+1;byType[g.type]=(byType[g.type]||0)+1;}
const comps=(await eda.sch_PrimitiveComponent.getAll()||[]).filter(c=>!/port/i.test(String(c.getState_ComponentType&&c.getState_ComponentType())));
return {saved:true,ncSet:nc,errorCount:errors.length,byRule,byType,drcTotal:(drc||[]).length,netlistLen:(txt||'').length,components:comps.length,frames:(await eda.sch_PrimitiveRectangle.getAll()||[]).length,texts:(await eda.sch_PrimitiveText.getAll()||[]).length};
