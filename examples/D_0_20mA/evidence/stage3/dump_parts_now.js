const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cs=await eda.sch_PrimitiveComponent.getAll();
const out=[];
for(const c of cs){
  if(c.componentType!=='part') continue;
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  out.push({des:c.designator,name:c.name,uuid:c.uniqueId,x:c.x,y:c.y,rot:c.rotation,mirror:c.mirror,
    compUuid:(c.component||{}).uuid,compName:(c.component||{}).name,
    symUuid:(c.symbol||{}).uuid,symName:(c.symbol||{}).name,symLib:(c.symbol||{}).libraryUuid,
    fpName:(c.footprint||{}).name,
    pins:(pins||[]).map(p=>({n:String(p.pinNumber||p.number||p.padNumber),x:p.x,y:p.y,len:p.pinLength,rot:p.rotation}))});
}
return out;
