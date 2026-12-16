const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
let dp=0;
const comps=await eda.sch_PrimitiveComponent.getAll();
for(const c of (comps||[])){ try{ if(c.getState_ComponentType&&/port/i.test(String(c.getState_ComponentType()))){ await eda.sch_PrimitiveComponent.delete(c.getState_PrimitiveId()); dp++; } }catch(e){} }
await new Promise(r=>setTimeout(r,600));
return {portsDeleted:dp};
