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
const parts=cs.filter(c=>c.componentType==='part');
const pinXY={};
for(const c of parts){
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  for(const p of (pins||[])) pinXY[(c.designator||c.name)+'.'+(p.pinNumber||p.number)]={x:p.x,y:p.y};
}
const wires=await eda.sch_PrimitiveWire.getAll();
const netAt={};
for(const w of wires){ const L=w.line||[]; for(let i=0;i<L.length;i+=2){ const k=Math.round(L[i])+','+Math.round(L[i+1]); (netAt[k]=netAt[k]||[]).push(w.net||'(empty)'); } }
const vbus=(nets['VBUS']||[]).map(k=>{ const xy=pinXY[k]; return {pin:k, xy, wireNets: xy?netAt[Math.round(xy.x)+','+Math.round(xy.y)]||[]:null}; });
const allNets={}; for(const k of Object.keys(nets)) allNets[k]=nets[k].length;
return {vbus, netCounts:allNets};
