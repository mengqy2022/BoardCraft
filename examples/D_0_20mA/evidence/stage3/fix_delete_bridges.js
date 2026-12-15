const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cs=await eda.sch_PrimitiveComponent.getAll();
const parts=cs.filter(c=>c.componentType==='part');
const flags=cs.filter(c=>c.componentType==='netflag');
const goals={};
for(const f of flags){ (goals[f.name]=goals[f.name]||[]).push({x:f.x,y:f.y}); }

// 目标：脱网引脚 -> (引脚坐标, 期望网名)
const TARGETS=[['C14','1','+3V3'],['R12','1','+3V3'],['R13','1','+3V3'],['U5','3','+3V3'],
 ['C13','2','+12V'],['Q1','2','+12V'],['R3','2','+12V'],
 ['C6','1','GND'],['C18','2','GND'],['C19','1','GND'],['U2','2','GND'],['X1','2','GND'],['X1','4','GND'],
 ['U1','4','VBUS']];

const wires=await eda.sch_PrimitiveWire.getAll();
const adj={};
for(const w of wires){
  const L=w.line||[]; const id=w.primitiveId;
  const pts=[]; for(let i=0;i<L.length;i+=2) pts.push([L[i],L[i+1]]);
  for(let i=0;i<pts.length-1;i++){
    const a=pts[i],b=pts[i+1];
    const ka=a[0].toFixed(3)+','+a[1].toFixed(3), kb=b[0].toFixed(3)+','+b[1].toFixed(3);
    (adj[ka]=adj[ka]||[]).push({o:kb,id,net:w.net||''});
    (adj[kb]=adj[kb]||[]).push({o:ka,id,net:w.net||''});
  }
}
// 对每个目标：找"从引脚点到符号锚点"路径上所有空网名组 → 删除
const toDelete={};
const rep=[];
for(const [des,pin,net] of TARGETS){
  const c=parts.find(x=>x.designator===des);
  if(!c) continue;
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  const p=pins.find(x=>String(x.pinNumber||x.number||x.padNumber)===String(pin));
  if(!p) continue;
  const start=p.x.toFixed(3)+','+p.y.toFixed(3);
  const seen=new Set([start]); let q=[[start,[]]]; let found=null;
  while(q.length && !found){
    const [node,path]=q.shift();
    for(const e of (adj[node]||[])){
      if(seen.has(e.o)) continue;
      seen.add(e.o);
      const np=path.concat([e]);
      const o=e.o.split(',').map(Number);
      if((goals[net]||[]).some(g=>Math.abs(g.x-o[0])<1e-3&&Math.abs(g.y-o[1])<1e-3)){ found=np; break; }
      q.push([e.o,np]);
    }
  }
  if(!found){ rep.push(des+'.'+pin+'['+net+']:no-path'); continue; }
  const empties=[...new Set(found.filter(e=>!e.net).map(e=>e.id))];
  empties.forEach(id=>{ (toDelete[id]=toDelete[id]||[]).push(net); });
  rep.push(des+'.'+pin+'['+net+']:del='+empties.length);
}
// 执行删除
let deleted=0, dfail=[];
for(const id of Object.keys(toDelete)){
  try{ const r=await eda.sch_PrimitiveWire.delete(id); deleted++; }
  catch(e){ dfail.push(id+':'+String(e).slice(0,60)); }
}
await new Promise(r=>setTimeout(r,1200));
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});
// 验证：重新读网表
const nl=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const res={};
for(const [uid,c] of Object.entries(nl.components)){
  const des=c.props&&c.props.Designator;
  for(const [pn,info] of Object.entries(c.pinInfoMap||{})){
    if(info&&info.net) res[(des||uid)+'.'+pn]=info.net;
  }
}
const rows=TARGETS.map(([d,p,w])=>({pin:d+'.'+p,want:w,got:res[d+'.'+p]||'(EMPTY)'}));
const nc={}; for(const v of Object.values(res)) nc[v]=(nc[v]||0)+1;
return {rep, toDelete:Object.keys(toDelete).length, deleted, dfail, rows, netCounts:{GND:nc.GND,'+3V3':nc['+3V3'],'+12V':nc['+12V'],VBUS:nc.VBUS}, stillBad:rows.filter(r=>r.got!==r.want)};
