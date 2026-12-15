const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const comps=await eda.sch_PrimitiveComponent.getAll();
const list=[];
for(const c of comps){
  const ps=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  const pins=(ps||[]).map(p=>({n:String(p.pinNumber||p.number||p.pinNumber),x:p.x,y:p.y,net:p.net||''}));
  list.push({des:c.designator||c.name, x:c.x, y:c.y, rot:c.rotation||0, lib:c.name||c.symbolName||'', pins});
}
const texts=await eda.sch_PrimitiveText.getAll();
return {comps:list, texts:texts.map(t=>({x:t.x,y:t.y,s:t.text||t.content||t.string}))};
