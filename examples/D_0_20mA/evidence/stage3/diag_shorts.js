const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const wires=await eda.sch_PrimitiveWire.getAll();
const cs=await eda.sch_PrimitiveComponent.getAll();
const parts=cs.filter(c=>c.componentType==='part');
const flags=cs.filter(c=>c.componentType==='netflag');
const ids=['8a9bb0e809ce6941','59a5578c9d687112','78d9793b943d289a','d1890070160c8265','87b63ca1e503a07c'];
const det=wires.filter(w=>ids.includes(w.primitiveId)).map(w=>({id:w.primitiveId,net:w.net,line:w.line}));
// 各器件引脚坐标
const pinInfo=[];
for(const c of parts){
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  for(const p of (pins||[])) pinInfo.push({des:c.designator,pin:String(p.pinNumber||p.number||p.padNumber),x:p.x,y:p.y});
}
// VBUS 相关：原工程 VBUS 焊盘
const flagVBUS=flags.filter(f=>f.name==='VBUS').map(f=>({x:f.x,y:f.y}));
return {det, flagVBUS, pinInfoSample:pinInfo.filter(p=>['U1','R1','R2','C1','C2','D3'].includes(p.des))};
