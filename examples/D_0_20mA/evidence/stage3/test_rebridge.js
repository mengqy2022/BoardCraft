const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
// U5.3 @ (870,615); 最近 +3V3 符号 @ (855,615)
// 新建一条从 (870,615) 到 (855,615) 的导线，net='+3V3'
const w=await eda.sch_PrimitiveWire.create([870,615,855,615],'+3V3');
const id=w&&w.getState_PrimitiveId?w.getState_PrimitiveId():null;
await new Promise(r=>setTimeout(r,1200));
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:60000});
const nl=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
let u5p3=null;
for(const [uid,c] of Object.entries(nl.components)){
  if(c.props&&c.props.Designator==='U5'){ const pi=c.pinInfoMap&&c.pinInfoMap['3']; u5p3=pi&&pi.net; }
}
const c6=await eda.sch_PrimitiveComponent.getAll();
const cs=c6.filter(x=>x.designator==='U5')[0];
const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(cs.primitiveId);
const p3=pins.find(x=>String(x.pinNumber||x.number)==='3');
const wAll=await eda.sch_PrimitiveWire.getAll();
const mine=wAll.find(x=>x.primitiveId===id);
return {created:id, createdNet:mine?mine.net:null, nlU5p3:u5p3, pinNet:p3.net, line:mine?mine.line:null};
