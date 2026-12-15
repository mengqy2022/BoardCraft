const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cs=await eda.sch_PrimitiveComponent.getAll();
const parts=cs.filter(c=>c.componentType==='part');
const wires=await eda.sch_PrimitiveWire.getAll();
const flags=cs.filter(c=>c.componentType==='netflag');
const goals={};
for(const f of flags){ (goals[f.name]=goals[f.name]||[]).push({x:f.x,y:f.y,id:f.primitiveId}); }

const adj={};
for(const w of wires){
  const L=w.line||[]; const id=w.primitiveId;
  const pts=[]; for(let i=0;i<L.length;i+=2) pts.push([L[i],L[i+1]]);
  for(let i=0;i<pts.length-1;i++){
    const a=pts[i],b=pts[i+1];
    const ka=a[0].toFixed(3)+','+a[1].toFixed(3), kb=b[0].toFixed(3)+','+b[1].toFixed(3);
    (adj[ka]=adj[ka]||[]).push({o:kb,id,net:w.net||'',a,b});
    (adj[kb]=adj[kb]||[]).push({o:ka,id,net:w.net||'',a,b});
  }
}
// 剩余脱网引脚（来自网表读数）
const TARGETS=[['C14','1','+3V3'],['R12','1','+3V3'],['R13','1','+3V3'],['U5','3','+3V3'],
 ['C13','2','+12V'],['Q1','2','+12V'],['R3','2','+12V'],
 ['C6','1','GND'],['C18','2','GND'],['C19','1','GND'],['U2','2','GND'],['X1','2','GND'],['X1','4','GND'],
 ['U1','4','VBUS']];
const report=[];
for(const [des,pin,net] of TARGETS){
  const c=parts.find(x=>x.designator===des);
  if(!c){ report.push(des+'.'+pin+':no-comp'); continue; }
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  const p=pins.find(x=>String(x.pinNumber||x.number||x.padNumber)===String(pin));
  if(!p){ report.push(des+'.'+pin+':no-pin'); continue; }
  const start=p.x.toFixed(3)+','+p.y.toFixed(3);
  // 找该引脚点所在的所有导线组
  const atStart=(adj[start]||[]).map(e=>({id:e.id,net:e.net}));
  // BFS 找通往同名符号的路径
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
  report.push({pin:des+'.'+pin,net,atStart,pathFound:found?found.length:0,pathNets:found?found.map(e=>e.net||'(empty)'):null,
               pathIds:found?found.map(e=>e.id):null, goalAnchors:(goals[net]||[]).length});
}
return report;
