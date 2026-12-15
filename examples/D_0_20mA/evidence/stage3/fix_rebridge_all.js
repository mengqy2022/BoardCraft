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
const T=[['R13','1','+3V3'],['C13','2','+12V'],['U2','2','GND'],['X1','2','GND'],['X1','4','GND'],['U1','4','VBUS']];
const rep=[]; const created=[];
for(const [des,pin,net] of T){
  const c=parts.find(x=>x.designator===des);
  if(!c){ rep.push(des+'.'+pin+':no-comp'); continue; }
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  const p=pins.find(x=>String(x.pinNumber||x.number||x.padNumber)===String(pin));
  if(!p){ rep.push(des+'.'+pin+':no-pin'); continue; }
  const start=p.x.toFixed(3)+','+p.y.toFixed(3);
  const at=(adj[start]||[]);
  let from=null;
  if(at.length){
    // 已有导线：从引脚点沿导线走到命名组端点
    for(const e of at){
      if(e.net===net){ from={x:p.x,y:p.y}; break; }
      const o=e.o.split(',').map(Number);
      // 找该导线的命名端点
      const w=wires.find(x=>x.primitiveId===e.id);
      const L=w.line||[]; const pts=[]; for(let i=0;i<L.length;i+=2) pts.push([L[i],L[i+1]]);
      for(const q of pts){
        const k=q[0].toFixed(3)+','+q[1].toFixed(3);
        const nb=(adj[k]||[]).filter(z=>z.id!==e.id);
        if(nb.some(z=>z.net===net)){ from={x:q[0],y:q[1]}; break; }
      }
      if(from) break;
    }
  }
  if(!from){
    // 孤立引脚：连到最近的同名符号
    const gs=(goals[net]||[]).map(g=>({x:g.x,y:g.y,d:Math.hypot(g.x-p.x,g.y-p.y)})).sort((a,b)=>a.d-b.d);
    if(!gs.length){ rep.push(des+'.'+pin+'['+net+']:no-symbol'); continue; }
    const g=gs[0];
    // 检查中间是否有障碍（其他导线占用）；先尝试直接连
    from={x:p.x,y:p.y}; var target={x:g.x,y:g.y};
    // 建线：正交折线
    const mid=Math.abs(g.x-p.x)>Math.abs(g.y-p.y) ? {x:g.x,y:p.y} : {x:p.x,y:g.y};
    const line=[p.x,p.y, mid.x,mid.y, g.x,g.y];
    try{
      const w=await eda.sch_PrimitiveWire.create(line,net);
      created.push({pin:des+'.'+pin,net,id:w&&w.getState_PrimitiveId?w.getState_PrimitiveId():null});
      rep.push(des+'.'+pin+'['+net+']:created isolated->symbol');
    }catch(e){ rep.push(des+'.'+pin+'['+net+']:create-fail '+String(e).slice(0,50)); }
    continue;
  }
  // 从 from 到符号的最短连线
  const gs=(goals[net]||[]).map(g=>({x:g.x,y:g.y,d:Math.hypot(g.x-from.x,g.y-from.y)})).sort((a,b)=>a.d-b.d);
  const g=gs[0];
  const line=[from.x,from.y, g.x,g.y];
  try{
    const w=await eda.sch_PrimitiveWire.create(line,net);
    created.push({pin:des+'.'+pin,net,id:w&&w.getState_PrimitiveId?w.getState_PrimitiveId():null,from,to:g});
    rep.push(des+'.'+pin+'['+net+']:rebridged '+JSON.stringify(from)+'->'+JSON.stringify(g));
  }catch(e){ rep.push(des+'.'+pin+'['+net+']:create-fail '+String(e).slice(0,50)); }
}
await new Promise(r=>setTimeout(r,1500));
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});
const nl=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const res={};
for(const [uid,c] of Object.entries(nl.components)){
  const des=c.props&&c.props.Designator;
  for(const [pn,info] of Object.entries(c.pinInfoMap||{})) if(info&&info.net) res[(des||uid)+'.'+pn]=info.net;
}
const rows=T.map(([d,p,w])=>({pin:d+'.'+p,want:w,got:res[d+'.'+p]||'(EMPTY)'}));
const nc={}; for(const v of Object.values(res)) nc[v]=(nc[v]||0)+1;
return {rep,created,rows,netCounts:{GND:nc.GND,'+3V3':nc['+3V3'],'+12V':nc['+12V'],VBUS:nc.VBUS},stillBad:rows.filter(r=>r.got!==r.want)};
