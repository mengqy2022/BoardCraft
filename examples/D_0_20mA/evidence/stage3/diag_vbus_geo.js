const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cs=await eda.sch_PrimitiveComponent.getAll();
const parts=cs.filter(c=>c.componentType==='part');
const flags=cs.filter(c=>c.componentType==='netflag'&&c.name==='VBUS');
const wires=await eda.sch_PrimitiveWire.getAll();
// 收集区域内的所有引脚与导线端点，找一条避开 (310,730) 和 (420,740) 的路
const box={x0:290,x1:440,y0:700,y1:790};
const inBox=[];
for(const c of parts){
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  for(const p of (pins||[])) if(p.x>=box.x0&&p.x<=box.x1&&p.y>=box.y0&&p.y<=box.y1) inBox.push({k:(c.designator||c.name)+'.'+(p.pinNumber||p.number),x:p.x,y:p.y});
}
const segs=[];
for(const w of wires){ const L=w.line||[]; const pts=[]; for(let i=0;i<L.length;i+=2) pts.push([L[i],L[i+1]]);
  for(let i=0;i<pts.length-1;i++) segs.push({a:pts[i],b:pts[i+1],net:w.net||''}); }
// VBUS 符号锚点
const vg=flags.map(f=>({x:f.x,y:f.y}));
// 收集 VBUS 命名导线的几何（作为可连接目标）
const vbusSegs=segs.filter(s=>s.net==='VBUS').map(s=>[s.a,s.b]);
const ptsOfVbus=new Set();
for(const [a,b] of vbusSegs){ ptsOfVbus.add(a[0].toFixed(2)+','+a[1].toFixed(2)); ptsOfVbus.add(b[0].toFixed(2)+','+b[1].toFixed(2)); }
// U1.4 = (380,730)
const start={x:380,y:730};
// BFS 在 (不穿越其它引脚) 的前提下找最近的 VBUS 点
const grid=5;
const isBlocked=(x,y)=>{
  const k=x.toFixed(2)+','+y.toFixed(2);
  if(ptsOfVbus.has(k)) return false;
  for(const p of inBox){ if(Math.abs(p.x-x)<0.5&&Math.abs(p.y-y)<0.5) return true; }
  return false;
};
const q=[]; const seen=new Set();
for(const vg2 of vg){ const k=vg2.x.toFixed(2)+','+vg2.y.toFixed(2); if(!seen.has(k)){seen.add(k); q.push([vg2,[]]);} }
let found=null;
while(q.length && !found){
  const [cur,path]=q.shift();
  for(const [dx,dy] of [[grid,0],[-grid,0],[0,grid],[0,-grid]]){
    const nx=cur.x+dx, ny=cur.y+dy;
    const k=nx.toFixed(2)+','+ny.toFixed(2);
    if(seen.has(k)) continue;
    seen.add(k);
    if(isBlocked(nx,ny)) continue;
    const np=path.concat([[nx,ny]]);
    if(ptsOfVbus.has(k)){ found={target:{x:nx,y:ny}, path:np}; break; }
    q.push([{x:nx,y:ny},np]);
  }
}
return {inBox, vbusFlags:vg, found:found?{target:found.target,pathLen:found.path.length,path:found.path}:null, vbusPts:[...ptsOfVbus].slice(0,30)};
