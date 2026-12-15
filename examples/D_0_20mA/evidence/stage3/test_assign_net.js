const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
// 取 C7.2 引脚所在的空网名导线组
const cs=await eda.sch_PrimitiveComponent.getAll();
const c7=cs.find(c=>c.designator==='C7');
const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c7.primitiveId);
const p2=pins.find(p=>String(p.pinNumber||p.number)=='2');
const wires=await eda.sch_PrimitiveWire.getAll();
const hit=wires.filter(w=>{
  const L=w.getState?w.getState_Line():w.line;
  const pts=[]; for(let i=0;i<L.length;i+=2) pts.push([L[i],L[i+1]]);
  return pts.some(q=>Math.abs(q[0]-p2.x)<0.01 && Math.abs(q[1]-p2.y)<0.01);
});
const info=hit.map(w=>({id:w.primitiveId||w.getState_PrimitiveId(), net:w.getState?w.getState_Net():w.net, line:(w.getState?w.getState_Line():w.line).slice(0,4)}));
return {pin:{x:p2.x,y:p2.y,net:p2.net}, hitCount:hit.length, info};
