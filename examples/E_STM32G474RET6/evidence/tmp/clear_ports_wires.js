const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
let dp=0,dw=0;
const comps=await eda.sch_PrimitiveComponent.getAll();
for(const c of (comps||[])){ try{ if(c.getState_ComponentType&&/port/i.test(String(c.getState_ComponentType()))){ await eda.sch_PrimitiveComponent.delete(c.getState_PrimitiveId()); dp++; } }catch(e){} }
const wires=await eda.sch_PrimitiveWire.getAll();
for(const w of (wires||[])){ try{ await eda.sch_PrimitiveWire.delete(w.getState_PrimitiveId()); dw++; }catch(e){} }
await new Promise(r=>setTimeout(r,800));
return {portsDeleted:dp,wiresDeleted:dw,portsLeft:(await eda.sch_PrimitiveComponent.getAll()||[]).filter(c=>/port/i.test(String(c.getState_ComponentType&&c.getState_ComponentType()))).length};
