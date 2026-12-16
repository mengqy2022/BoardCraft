const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const drc=await eda.sch_Drc.check(true,false,true);
const dan=(drc||[]).filter(g=>g.rule==='SHOWDANDLING');
const wires=await eda.sch_PrimitiveWire.getAll();
const out=[];
for(const g of dan){ for(const p of (g.primitives||[])){
  const w=(wires||[]).find(x=>x.getState_PrimitiveId()===p.primitiveId);
  out.push({pid:p.primitiveId,name:p.name,line:w?w.getState_Line():null,net:w?w.getState_Net():null});
}}
return {count:dan.length,out:out.slice(0,15)};
