// 导出当前工程的：网络符号位置、导线(net+端点)、当前网表成员
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cs=await eda.sch_PrimitiveComponent.getAll();
const flags=cs.filter(c=>c.componentType==='netflag').map(f=>({name:f.name||f.designator,x:f.x,y:f.y,rot:f.rotation,id:f.primitiveId}));
const wires=await eda.sch_PrimitiveWire.getAll();
const wout=wires.map(w=>{
  const L=w.line||[]; const pts=[];
  for(let i=0;i<L.length;i+=2) pts.push([L[i],L[i+1]]);
  return {net:w.net,id:w.primitiveId,pts};
});
const nl=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const nets={};
for(const uid of Object.keys(nl.components)){
  const c=nl.components[uid]; const des=(c.props&&c.props.Designator)||uid;
  const pm=c.pinInfoMap||{};
  for(const pn of Object.keys(pm)){ const info=pm[pn]; if(info&&info.net){ (nets[info.net]=nets[info.net]||[]).push(des+'.'+pn); } }
}
return {flags,wires:wout,nets,netsCount:Object.keys(nets).length};
