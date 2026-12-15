const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const nl=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const nets={};
for(const uid of Object.keys(nl.components)){
  const c=nl.components[uid]; const des=c.props&&c.props.Designator;
  const pm=c.pinInfoMap||{};
  for(const pn of Object.keys(pm)){ const info=pm[pn]; if(info&&info.net){ const k=info.net; (nets[k]=nets[k]||[]).push((des||uid)+'.'+pn); } }
}
const cs=await eda.sch_PrimitiveComponent.getAll();
const flags=cs.filter(c=>c.componentType==='netflag');
const parts=cs.filter(c=>c.componentType==='part');
const pinAt={};
for(const c of parts){
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  for(const p of (pins||[])) pinAt[Math.round(p.x)+','+Math.round(p.y)]=(c.designator||c.name)+'.'+(p.pinNumber||p.number);
}
const wires=await eda.sch_PrimitiveWire.getAll();
const wNet={};
for(const w of wires){ const L=w.line||[]; for(let i=0;i<L.length;i+=2){ const k=Math.round(L[i])+','+Math.round(L[i+1]); (wNet[k]=wNet[k]||[]).push(w.net||'(empty)'); } }
const target=['$1N21','$1N15'];
const out={};
for(const t of target){
  const pins=nets[t]||[];
  out[t]={pins, detail:pins.map(k=>{
    const [d,p]=k.split('.'); const c=parts.find(x=>x.designator===d);
    return {pin:k};
  })};
}
// 找 $1N21 相关导线
const w21=wires.filter(w=>w.net==='$1N21'||w.net==='$1N15').map(w=>({id:w.primitiveId,net:w.net,line:w.line}));
return {nets21:nets['$1N21'], nets15:nets['$1N15'], wires21:w21, vbusPins:(nets['VBUS']||[]).length};
