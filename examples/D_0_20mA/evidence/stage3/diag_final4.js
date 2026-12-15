const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cs=await eda.sch_PrimitiveComponent.getAll();
const parts=cs.filter(c=>c.componentType==='part');
const flags=cs.filter(c=>c.componentType==='netflag');
const wires=await eda.sch_PrimitiveWire.getAll();
const pinAt={};
for(const c of parts){
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  for(const p of (pins||[])) pinAt[(c.designator||c.name)+'.'+(p.pinNumber||p.number)]={x:p.x,y:p.y};
}
const wireAt={};
for(const w of wires){ const L=w.line||[]; for(let i=0;i<L.length;i+=2){ const k=Math.round(L[i])+','+Math.round(L[i+1]); (wireAt[k]=wireAt[k]||[]).push({net:w.net||'',id:w.primitiveId,line:w.line}); } }
const flagAt={};
for(const f of flags){ const k=Math.round(f.x)+','+Math.round(f.y); (flagAt[k]=flagAt[k]||[]).push(f.name); }
// 关注的引脚
const watch=['D1.2','L1.2','U1.3','Q1.3','R8.2','R9.2','C1.2','C5.2','U1.5'];
const out={};
for(const w of watch){
  const xy=pinAt[w];
  if(!xy){ out[w]={err:'no-pin'}; continue; }
  const k=Math.round(xy.x)+','+Math.round(xy.y);
  out[w]={xy, wiresAt:wireAt[k]||[], flagsAt:flagAt[k]||[]};
}
// 各网络符号锚点（用于找可连接的命名组）
const flagList=flags.map(f=>({name:f.name,x:f.x,y:f.y}));
return {watch:out, flagList:flagList.filter(f=>['VBUS','GND','+3V3','+12V','$1N18','$1N21'].includes(f.name)||f.name==='$1N18'||f.name==='$1N21')};
