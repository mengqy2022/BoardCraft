const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cs=await eda.sch_PrimitiveComponent.getAll();
const flags=cs.filter(c=>c.componentType==='netflag');
const parts=cs.filter(c=>c.componentType==='part');
const at={};
for(const f of flags) at[Math.round(f.x)+','+Math.round(f.y)]=(at[Math.round(f.x)+','+Math.round(f.y)]||[]).concat(['FLAG:'+f.name]);
for(const c of parts){
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  for(const p of (pins||[])) at[Math.round(p.x)+','+Math.round(p.y)]=(at[Math.round(p.x)+','+Math.round(p.y)]||[]).concat(['PIN:'+c.designator+'.'+(p.pinNumber||p.number)]);
}
const wires=await eda.sch_PrimitiveWire.getAll();
const wt={};
for(const w of wires){ const L=w.line||[];
  for(let i=0;i<L.length;i+=2){ const k=Math.round(L[i])+','+Math.round(L[i+1]);
    wt[k]=(wt[k]||[]).concat([w.net||'(empty)']); } }
const interesting=['405,470','510,400','265,630','855,615','1045,775','615,515','310,590','400,300','525,260'];
const out={};
for(const k of interesting){ out[k]={objects:at[k]||[], wires:wt[k]||[]}; }
return out;
