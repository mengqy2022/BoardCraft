const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cs=await eda.sch_PrimitiveComponent.getAll();
const parts=cs.filter(c=>c.componentType==='part');
const flags=cs.filter(c=>c.componentType==='netflag');
const goals={}; for(const f of flags){ (goals[f.name]=goals[f.name]||[]).push({x:f.x,y:f.y}); }
const wires=await eda.sch_PrimitiveWire.getAll();
const adj={};
for(const w of wires){ const L=w.line||[]; const id=w.primitiveId;
  const pts=[]; for(let i=0;i<L.length;i+=2) pts.push([L[i],L[i+1]]);
  for(let i=0;i<pts.length-1;i++){ const a=pts[i],b=pts[i+1];
    const ka=a[0].toFixed(3)+','+a[1].toFixed(3), kb=b[0].toFixed(3)+','+b[1].toFixed(3);
    (adj[ka]=adj[ka]||[]).push({o:kb,id,net:w.net||''});
    (adj[kb]=adj[kb]||[]).push({o:ka,id,net:w.net||''}); }
}
const T=[['R13','1','+3V3'],['U5','3','+3V3'],['C13','2','+12V'],['U2','2','GND'],['X1','2','GND'],['X1','4','GND'],['U1','4','VBUS']];
const out=[];
for(const [des,pin,net] of T){
  const c=parts.find(x=>x.designator===des);
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  const p=pins.find(x=>String(x.pinNumber||x.number||x.padNumber)===String(pin));
  const start=p.x.toFixed(3)+','+p.y.toFixed(3);
  const at=(adj[start]||[]).map(e=>({id:e.id,net:e.net,o:e.o}));
  const near=(goals[net]||[]).map(g=>({x:g.x,y:g.y,d:Math.hypot(g.x-p.x,g.y-p.y)})).sort((a,b)=>a.d-b.d).slice(0,3);
  out.push({pin:des+'.'+pin,net,x:p.x,y:p.y,at,near});
}
return out;
