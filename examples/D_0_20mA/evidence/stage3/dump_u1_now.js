const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cs=await eda.sch_PrimitiveComponent.getAll();
const out={};
for(const des of ['U1','U3','U6']){
  const c=cs.find(x=>x.designator===des);
  if(!c){ out[des]='missing'; continue; }
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  out[des]={name:c.name,component:c.component,symbol:c.symbol,footprint:c.footprint,net:c.net,x:c.x,y:c.y,rot:c.rotation,
    pins:(pins||[]).map(p=>({n:String(p.pinNumber||p.number),x:p.x,y:p.y,len:p.pinLength,rot:p.rotation}))};
}
return out;
