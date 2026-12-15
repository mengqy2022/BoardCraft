const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cs=await eda.sch_PrimitiveComponent.getAll();
const out={};
for(const c of cs){
  const rec={t:c.componentType,des:c.designator,name:c.name,x:c.x,y:c.y,net:c.net};
  if(c.componentType==='part'){
    const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
    rec.pins=(pins||[]).map(p=>({n:String(p.pinNumber||p.number),nc:p.noConnected,op:p.otherProperty?JSON.stringify(p.otherProperty).slice(0,120):null}));
  }
  if(c.net) out[c.designator||c.name]=rec;
}
// 只输出有 net 的器件
const flagged=Object.keys(out).filter(k=>out[k].net);
const res={flaggedCount:flagged.length, flagged:{}};
for(const k of flagged) res.flagged[k]={t:out[k].t,net:out[k].net,x:out[k].x,y:out[k].y};
// Q1/R8/R9 的引脚 NC 状态
const q={};
for(const des of ['Q1','R8','R9']){
  const c=cs.find(x=>x.designator===des);
  if(!c){ q[des]='missing'; continue; }
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  q[des]={net:c.net, pins:(pins||[]).map(p=>({n:String(p.pinNumber||p.number),nc:p.noConnected,op:p.otherProperty?JSON.stringify(p.otherProperty):null}))};
}
// 统计所有器件的 noConnected
let ncCount=0, ncParts={};
for(const c of cs){
  if(c.componentType!=='part') continue;
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  const n=(pins||[]).filter(p=>p.noConnected).length;
  if(n){ ncCount+=n; ncParts[c.designator]=n; }
}
res.ncCount=ncCount; res.ncParts=ncParts; res.Q1R8R9=q;
return res;
