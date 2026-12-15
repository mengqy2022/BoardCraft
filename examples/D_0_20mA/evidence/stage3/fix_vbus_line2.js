const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cs=await eda.sch_PrimitiveComponent.getAll();
const parts=cs.filter(c=>c.componentType==='part');
let wires=await eda.sch_PrimitiveWire.getAll();
// 1) 删除刚建的错误线（包含 380,765 的）
const bad=wires.filter(w=>{const L=w.line||[];for(let i=0;i<L.length;i+=2){if(Math.abs(L[i]-380)<0.5&&Math.abs(L[i+1]-765)<0.5)return true;}return false;});
for(const w of bad){ try{ await eda.sch_PrimitiveWire.delete(w.primitiveId); }catch(e){} }
await new Promise(r=>setTimeout(r,900));
// 2) 重新取区域内引脚，找一条 U1.4(380,730) -> VBUS 组的安全路径
wires=await eda.sch_PrimitiveWire.getAll();
const box={x0:200,x1:440,y0:690,y1:800};
const pins=[];
for(const c of parts){
  const pp=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  for(const p of (pp||[])) if(p.x>=box.x0&&p.x<=box.x1&&p.y>=box.y0&&p.y<=box.y1) pins.push({k:(c.designator||c.name)+'.'+(p.pinNumber||p.number),x:p.x,y:p.y});
}
// VBUS 组端点（当前已命名为 VBUS 的导线端点）
const vbusPts=new Set();
for(const w of wires){ if(w.net==='VBUS'){ const L=w.line||[]; for(let i=0;i<L.length;i+=2) vbusPts.add(Math.round(L[i])+','+Math.round(L[i+1])); } }
const blocked=new Set(pins.map(p=>Math.round(p.x)+','+Math.round(p.y)));
const start={x:380,y:730};
// BFS（网格 5mil），目标 = vbusPts 且不在 blocked
const G=5; const q=[[start,[]]]; const seen=new Set([start.x+','+start.y]); let found=null;
// BFS
while(q.length && !found){
  const [cur,path]=q.shift();
  for(const [dx,dy] of [[G,0],[-G,0],[0,G],[0,-G]]){
    const nx=cur.x+dx, ny=cur.y+dy;
    const k=nx+','+ny;
    if(seen.has(k)) continue;
    seen.add(k);
    if(blocked.has(k)) continue;
    const np=path.concat([[nx,ny]]);
    if(vbusPts.has(k)){ found={target:{x:nx,y:ny},path:np}; break; }
    if(np.length>200) continue;
    q.push([{x:nx,y:ny},np]);
  }
}
if(!found) return {ok:false, reason:'no-path', pins, vbusPts:[...vbusPts]};
// 3) 建线（压平为正交折线）
const raw=found.path.map(q=>Array.isArray(q)?q:[q.x,q.y]);
const pts=[[start.x,start.y]].concat(raw);
// 网格路径压缩为正交折线（合并共线相邻点）
const simple=[pts[0]];
for(let i=1;i<pts.length;i++){
  const p=pts[i]; const last=simple[simple.length-1];
  const n=simple.length;
  if(n>=2){
    const prev=simple[n-2];
    const collinear = (prev[0]===last[0]&&last[0]===p[0]) || (prev[1]===last[1]&&last[1]===p[1]);
    if(collinear){ simple[simple.length-1]=p; continue; }
  }
  simple.push(p);
}
const segs=[];
for(let i=0;i<simple.length-1;i++){
  const a=simple[i],b=simple[i+1];
  if(a[0]===b[0]&&a[1]===b[1]) continue;
  if(a[0]!==b[0]&&a[1]!==b[1]) { return {ok:false,reason:'diag',simple}; }
  segs.push([a[0],a[1],b[0],b[1]]);
}
let created=0, cfail=[];
for(const sg of segs){
  try{ const ww=await eda.sch_PrimitiveWire.create(sg,'VBUS'); if(ww)created++; else cfail.push(sg.join(',')); }
  catch(e){ cfail.push(sg.join(',')+':'+String(e).slice(0,40)); }
}
const w=null;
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
const nc={}; for(const k of Object.keys(nets)) nc[k]=nets[k].length;
return {ok:true, deleted:bad.length, pathLen:found.path.length, target:found.target, segs:segs, created, cfail,
        vbus:nets['VBUS'], netCounts:{GND:nc.GND,VBUS:nc.VBUS,'+3V3':nc['+3V3'],'+12V':nc['+12V']},
        drcCount:drc.length, drcRules:drc.reduce((o,d)=>(o[d.rule]=(o[d.rule]||0)+1,o),{}),
        onenet:drc.filter(d=>d.rule==='ONENETNAME').map(d=>d.net)};
