const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const drc=await eda.sch_Drc.check(true,false,true);
const fatal=(drc||[]).filter(g=>g.type==='fatalError');
const comps=await eda.sch_PrimitiveComponent.getAll();
const findPid=(pid)=>{
  const base=pid.replace(/-e\d+$/,'');
  const c=(comps||[]).find(x=>x.getState_PrimitiveId()===base||x.getState_PrimitiveId()===pid);
  if(c)return {kind:'component',des:c.getState_Designator(),name:c.getState_Name(),x:c.getState_X(),y:c.getState_Y(),type:c.getState_ComponentType()};
  return {kind:'unknown',pid};
};
const out=fatal.map(g=>({rule:g.rule,net:g.net,prims:(g.primitives||[]).map(p=>({pid:p.primitiveId,name:p.name,designator:p.designator,...findPid(p.primitiveId)}))}));
return {fatalCount:fatal.length,out};
