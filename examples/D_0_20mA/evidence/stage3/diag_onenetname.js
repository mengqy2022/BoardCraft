const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const drc=await eda.sch_Drc.check(true,false,true);
const full=drc.map(d=>{const o={}; for(const k of Object.keys(d)) o[k]=d[k]; return o;});
const wires=await eda.sch_PrimitiveWire.getAll();
// 找出所有被赋予多个网名的 WIRE 组：同一几何被多个 net
const geo={};
for(const w of wires){
  const key=w.line.map(n=>n.toFixed(3)).join(',');
  (geo[key]=geo[key]||[]).push(w.net);
}
const multi=Object.entries(geo).filter(([k,v])=>new Set(v.filter(Boolean)).size>1);
const named=geo['__none__'];
// 更直接：按连通分量找多网名组
const adj={};
for(const w of wires){ const L=w.line||[]; const id=w.primitiveId;
  const pts=[]; for(let i=0;i<L.length;i+=2) pts.push([L[i],L[i+1]]);
  for(let i=0;i<pts.length-1;i++){ const a=pts[i],b=pts[i+1];
    const ka=a[0].toFixed(3)+','+a[1].toFixed(3), kb=b[0].toFixed(3)+','+b[1].toFixed(3);
    (adj[ka]=adj[ka]||[]).push({o:kb,id,net:w.net||''});
    (adj[kb]=adj[kb]||[]).push({o:ka,id,net:w.net||''}); }
}
const seen=new Set(); const groups=[];
for(const w of wires){
  if(seen.has(w.primitiveId)) continue;
  const q=[[w.primitiveId]]; const comp=[]; seen.add(w.primitiveId);
  while(q.length){ const [cur]=q.shift(); comp.push(cur);
    const w2=wires.find(x=>x.primitiveId===cur);
    const L=w2.line||[]; const pts=[]; for(let i=0;i<L.length;i+=2) pts.push([L[i],L[i+1]]);
    for(const p of pts){ const k=p[0].toFixed(3)+','+p[1].toFixed(3);
      for(const e of (adj[k]||[])) if(!seen.has(e.id)){ seen.add(e.id); q.push([e.id]); } } }
  const nets=[...new Set(comp.map(id=>(wires.find(x=>x.primitiveId===id)||{}).net).filter(Boolean))];
  if(nets.length>1) groups.push({nets, ids:comp});
}
return {drcSample:full.slice(0,3), multiGeo:multi.length, multiNetGroups:groups.length, groups:groups.slice(0,12)};
