const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cs=await eda.sch_PrimitiveComponent.getAll();
const out=[];
for(const c of cs){
  if(c.componentType!=='part') continue;
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  const ps=(pins||[]).map(p=>({pin:p.pinNumber||p.number||p.padNumber, name:p.name, x:p.x, y:p.y, net:p.net||'', rot:p.rotation, flip:p.flip}));
  out.push({des:c.designator, uid:c.uniqueId, x:c.x, y:c.y, rot:c.rotation, mirror:c.mirror, pins:ps});
}
const flags=cs.filter(c=>c.componentType==='netflag').map(f=>({name:f.name,x:f.x,y:f.y,rot:f.rotation,mirror:f.mirror,sub:f.subPartName}));
const wires=(await eda.sch_PrimitiveWire.getAll()).map(w=>({net:w.net||'',line:w.line}));
return {parts:out, flags, wires};
