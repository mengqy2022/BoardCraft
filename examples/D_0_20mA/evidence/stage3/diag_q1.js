const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cs=await eda.sch_PrimitiveComponent.getAll();
// 1) 所有非 part 组件（含各种网络符号/标签）
const nonParts=cs.filter(c=>c.componentType!=='part').map(c=>({t:c.componentType,name:c.name||c.designator,x:c.x,y:c.y,rot:c.rotation,id:c.primitiveId}));
const types={}; for(const c of nonParts) types[c.t]=(types[c.t]||0)+1;
// 2) 端点附近组件
const near=nonParts.filter(c=>(980<=c.x<=1070&&660<=c.y<=760)).map(c=>({t:c.t,name:c.name,x:c.x,y:c.y}));
// 3) Q1/R8/R9 引脚明细
const pins={};
for(const des of ['Q1','R8','R9']){
  const c=cs.find(x=>x.designator===des);
  const ps=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  pins[des]=ps.map(p=>({pin:String(p.pinNumber||p.number),x:p.x,y:p.y,net:p.net,attrs:p.attributes||null,keys:Object.keys(p)}));
}
// 4) 网表原始：按 designator 找 component
const nl=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const byDes={};
for(const [uid,c] of Object.entries(nl.components)){
  const des=(c.props&&c.props.Designator)||uid;
  byDes[des]={uid,pinInfoMap:c.pinInfoMap};
}
const pick={};
for(const des of ['Q1','R8','R9','U1']) pick[des]=byDes[des]||'missing';
return {types, nonPartCount:nonParts.length, near, pins, pick, compKeys:Object.keys(nl)};
