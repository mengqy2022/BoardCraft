const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);

const cs=await eda.sch_PrimitiveComponent.getAll();
const wires=await eda.sch_PrimitiveWire.getAll();
const flags=cs.filter(c=>c.componentType==='netflag');

// 1) 收集每个网络符号的锚点，按名字分组
const goals={};
for(const f of flags){ (goals[f.name]=goals[f.name]||[]).push({x:f.x,y:f.y}); }

// 2) 建导线邻接表：点 -> [{other, wireId, net}]
const adj={};
for(const w of wires){
  const L=w.line||[]; const id=w.primitiveId;
  const pts=[]; for(let i=0;i<L.length;i+=2) pts.push([L[i],L[i+1]]);
  for(let i=0;i<pts.length-1;i++){
    const a=pts[i], b=pts[i+1];
    const ka=a[0].toFixed(3)+','+a[1].toFixed(3);
    const kb=b[0].toFixed(3)+','+b[1].toFixed(3);
    (adj[ka]=adj[ka]||[]).push({o:kb,id,net:w.net||'',a,b});
    (adj[kb]=adj[kb]||[]).push({o:ka,id,net:w.net||'',a,b});
  }
}

// 3) 目标脱网引脚
const TARGETS=[['C7','2','+3V3'],['R13','1','+3V3'],['U2','5','+3V3'],['U5','3','+3V3'],
 ['C3','2','+12V'],['C13','2','+12V'],['D1','1','+12V'],['R3','2','+12V'],
 ['U2','2','GND'],['X1','2','GND'],['X1','4','GND'],['U1','4','VBUS']];

const fix={}; // wireId -> net
const report=[];
for(const [des,pin,net] of TARGETS){
  const c=cs.find(x=>x.designator===des);
  if(!c){ report.push(des+'.'+pin+':no-comp'); continue; }
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  const p=pins.find(x=>String(x.pinNumber||x.number||x.padNumber)===String(pin));
  if(!p){ report.push(des+'.'+pin+':no-pin'); continue; }
  const start=p.x.toFixed(3)+','+p.y.toFixed(3);
  // BFS
  const seen=new Set([start]); let q=[[start,[]]]; let found=null;
  while(q.length && !found){
    const [node,path]=q.shift();
    for(const e of (adj[node]||[])){
      if(seen.has(e.o)) continue;
      seen.add(e.o);
      const np=path.concat([e]);
      const o=e.o.split(',').map(Number);
      const hit=(goals[net]||[]).some(g=>Math.abs(g.x-o[0])<1e-3 && Math.abs(g.y-o[1])<1e-3);
      if(hit){ found=np; break; }
      q.push([e.o,np]);
    }
  }
  if(!found){ report.push(des+'.'+pin+'['+net+']:no-path'); continue; }
  const empty=found.filter(e=>!e.net);
  for(const e of empty) fix[e.id]=net;
  report.push(des+'.'+pin+'['+net+']:path='+found.length+' emptyAssign='+empty.length);
}

// 4) 应用：setState_Net + done
let applied=0, failed=[];
for(const [id,net] of Object.entries(fix)){
  try{
    const o=await eda.sch_PrimitiveWire.get(id);
    if(!o){ failed.push(id+':notfound'); continue; }
    o.setState_Net(net);
    await o.done();
    applied++;
  }catch(e){ failed.push(id+':'+String(e).slice(0,60)); }
}
await new Promise(r=>setTimeout(r,1500));
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});
const after=await eda.sch_PrimitiveWire.getAll();
const byId={}; for(const w of after) byId[w.primitiveId]=w.net||'';
const verified=Object.entries(fix).filter(([id])=>byId[id]===net0(id));
function net0(id){ return fix[id]; }
return {report, toFix:Object.keys(fix).length, applied, failed, sample:Object.entries(fix).slice(0,6).map(([id,n])=>({id,n,now:byId[id]}))};
