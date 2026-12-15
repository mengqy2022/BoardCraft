const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cs=await eda.sch_PrimitiveComponent.getAll();
const parts=cs.filter(c=>c.componentType==='part');
const flags=cs.filter(c=>c.componentType==='netflag');
const wires=await eda.sch_PrimitiveWire.getAll();

// A) $1N69 组 -> GND：该组导线端点在哪？
const n69=wires.filter(w=>w.net==='$1N69').map(w=>({id:w.primitiveId,line:w.line}));
// 找该组内一个引脚点（Q1.3 @1035,735 等）作为落点
const A_TARGET={x:1035,y:735}, A_NET='GND';
// B) 孤立引脚 -> 目标网络与落点
//   D1.2(380,780) & L1.2(365,780) -> $1N18 组（原工程）
//   U1.3(310,730) -> $1N21 组（原工程 = 当前 $1N192）
//   C1.2(235,780), C5.2(255,630), U1.5(380,740) -> VBUS 组
const netsOfInterest=['$1N18','$1N192','VBUS','GND'];
// 收集每个网络的所有导线端点
const netPts={};
for(const w of wires){ const L=w.line||[]; for(let i=0;i<L.length;i+=2){ const k=Math.round(L[i])+','+Math.round(L[i+1]); (netPts[w.net]=netPts[w.net]||[]).push([L[i],L[i+1]]); } }
// 收集所有引脚（作为障碍）
const allPins=[];
for(const c of parts){
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  for(const p of (pins||[])) allPins.push({k:(c.designator||c.name)+'.'+(p.pinNumber||p.number),x:p.x,y:p.y});
}
const pinSet=new Set(allPins.map(p=>Math.round(p.x)+','+Math.round(p.y)));

function bfs(start, targetNet, blockedKeys){
  const G=5; const q=[[start.x,start.y,[]]]; const seen=new Set([start.x+','+start.y]);
  while(q.length){
    const [x,y,path]=q.shift();
    for(const [dx,dy] of [[G,0],[-G,0],[0,G],[0,-G]]){
      const nx=x+dx, ny=y+dy, k=nx+','+ny;
      if(seen.has(k)) continue;
      seen.add(k);
      if(blockedKeys.has(k)) continue;
      const np=path.concat([[nx,ny]]);
      if((netPts[targetNet]||[]).some(p=>Math.abs(p[0]-nx)<0.5&&Math.abs(p[1]-ny)<0.5)) return {target:[nx,ny],path:np};
      if(np.length>160) continue;
      q.push([nx,ny,np]);
    }
  }
  return null;
}
function createOrtho(pts, net){
  const simple=[pts[0]];
  for(let i=1;i<pts.length;i++){
    const p=pts[i], last=simple[simple.length-1], n=simple.length;
    if(n>=2){ const prev=simple[n-2];
      if((prev[0]===last[0]&&last[0]===p[0])||(prev[1]===last[1]&&last[1]===p[1])){ simple[simple.length-1]=p; continue; } }
    simple.push(p);
  }
  const segs=[];
  for(let i=0;i<simple.length-1;i++){ const a=simple[i],b=simple[i+1];
    if(a[0]!==b[0]&&a[1]!==b[1]) return {ok:false,reason:'diag'};
    if(a[0]!==b[0]||a[1]!==b[1]) segs.push([a[0],a[1],b[0],b[1]]); }
  let created=0;
  for(const sg of segs){ try{ const w=await eda.sch_PrimitiveWire.create(sg,net); if(w)created++; }catch(e){} }
  return {ok:true,created,segs};
}
// A) $1N69 -> GND：把 $1N69 组的网名直接改成 GND（该组不含其它命名组）
let aRes=null;
{
  const o=await eda.sch_PrimitiveWire.get(n69[0].id);
  try{ o.setState_Net('GND'); await o.done(); aRes={ok:true,id:n69[0].id}; }
  catch(e){ aRes={ok:false,err:String(e).slice(0,60)}; }
}
await new Promise(r=>setTimeout(r,900));
// B) 孤立引脚接网
const JOBS=[['D1.2',380,780,'$1N18'],['L1.2',365,780,'$1N18'],['U1.3',310,730,'$1N192'],
 ['C1.2',235,780,'VBUS'],['C5.2',255,630,'VBUS'],['U1.5',380,740,'VBUS']];
const bRes=[];
for(const [label,sx,sy,net] of JOBS){
  const blocked=new Set(pinSet);
  blocked.delete(Math.round(sx)+','+Math.round(sy));
  const path=bfs({x:sx,y:sy},net,blocked);
  if(!path){ bRes.push({label,net,ok:false,reason:'no-path'}); continue; }
  const pts=[[sx,sy]].concat(path.path);
  const cr=createOrtho(pts,net);
  bRes.push({label,net,ok:cr.ok,created:cr.created,segs:cr.segs,target:path.target});
}
await new Promise(r=>setTimeout(r,1200));
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});
const nl=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const nets={};
for(const uid of Object.keys(nl.components)){
  const c=nl.components[uid]; const des=c.props&&c.props.Designator;
  const pm=c.pinInfoMap||{};
  for(const pn of Object.keys(pm)){ const info=pm[pn]; if(info&&info.net){ (nets[info.net]=nets[info.net]||[]).push((des||uid)+'.'+pn); } }
}
const drc=await eda.sch_Drc.check(true,false,true);
return {aRes,bRes,nets,drcCount:drc.length,drcRules:drc.reduce((o,d)=>(o[d.rule]=(o[d.rule]||0)+1,o),{}),onenet:drc.filter(d=>d.rule==='ONENETNAME').map(d=>d.net)};
