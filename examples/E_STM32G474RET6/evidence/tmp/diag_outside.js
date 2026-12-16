const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const drc=await eda.sch_Drc.check(true,false,true);
const out=[];for(const g of (drc||[]).filter(g=>g.rule==='OBJECTOUTSIDESHEET'))for(const p of (g.primitives||[]))out.push(p.primitiveId);
const ov=[];for(const g of (drc||[]).filter(g=>g.rule==='OVERLAPPIN'))for(const p of (g.primitives||[]))ov.push(p.primitiveId);
const comps=await eda.sch_PrimitiveComponent.getAll();
const info=(ids)=>ids.map(pid=>{const c=(comps||[]).find(x=>x.getState_PrimitiveId()===pid);return c?{pid,net:c.getState_Name(),x:c.getState_X(),y:c.getState_Y(),type:c.getState_ComponentType()}:{pid,notfound:true};});
return {outside:info(out),overlap:info(ov)};
