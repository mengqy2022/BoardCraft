// 例子D 原理图收尾（第六轮）：
//  (A) 用正交折线重建 $1N69 网（Q1.3 / R8.2 / R9.2），create() 不接受斜线段
//  (B) 处理 ONENETNAME 多名告警
//  (C) 与原工程网表逐网比对
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);

const netsOf=async()=>{
  const nl=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
  const m={};
  for(const uid of Object.keys(nl.components)){
    const c=nl.components[uid]; const des=(c.props&&c.props.Designator)||uid;
    const pm=c.pinInfoMap||{};
    for(const pn of Object.keys(pm)){ const i=pm[pn]; if(i&&i.net){ (m[i.net]=m[i.net]||[]).push(des+'.'+pn); } }
  }
  return m;
};
const log={};

// ---------- A) 重建 $1N69 ----------
const n69wires=[
  {line:[1035,715, 1035,725, 1020,725, 1020,685, 990,685], net:'$1N69'},  // R9.2 -> R8.2
  {line:[1035,735, 1035,725], net:'$1N69'},                               // Q1.3 -> 汇合点
];
log.n69=[];
for(const w of n69wires){
  try{ const r=await eda.sch_PrimitiveWire.create(w.line,w.net); log.n69.push({ok:!!r,id:r&&r.primitiveId}); }
  catch(e){ log.n69.push({ok:false,err:String(e).slice(0,120)}); }
}
await new Promise(r=>setTimeout(r,1500));
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});
let m=await netsOf();
log.afterA={counts:Object.keys(m).length, gnd:m.GND?m.GND.length:0, n69:m['$1N69']||null};

// ---------- B) ONENETNAME ----------
let drc=await eda.sch_Drc.check(true,false,true);
log.drcA={count:drc.length, rules:drc.reduce((o,d)=>(o[d.rule]=(o[d.rule]||0)+1,o),{}),
  one:drc.filter(d=>d.rule==='ONENETNAME').map(d=>({net:d.net,ids:(d.primitives||[]).map(p=>p.primitiveId)})),
  float:drc.filter(d=>d.rule==='CHECKFLOATPIN').map(d=>JSON.stringify(d.primitives||[]).slice(0,400)),
  show:drc.filter(d=>d.rule==='SHOWDANDLING').map(d=>JSON.stringify(d).slice(0,300)),
  attr:drc.filter(d=>d.rule==='ATTRMATCHCODE').map(d=>JSON.stringify(d).slice(0,400))};

// 尝试清理多名：对 ONENETNAME 涉及的导线组清空追加名
const oneIds=new Set();
for(const d of drc) if(d.rule==='ONENETNAME') for(const p of (d.primitives||[])) oneIds.add(p.primitiveId);
log.clearNames=[];
for(const id of oneIds){
  try{
    const o=await eda.sch_PrimitiveWire.get(id);
    if(!o){ log.clearNames.push({id,err:'notfound'}); continue; }
    o.setState_Net(''); await o.done();
    log.clearNames.push({id,ok:true});
  }catch(e){ log.clearNames.push({id,err:String(e).slice(0,80)}); }
}
await new Promise(r=>setTimeout(r,1500));
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});
drc=await eda.sch_Drc.check(true,false,true);
m=await netsOf();
log.drcB={count:drc.length, rules:drc.reduce((o,d)=>(o[d.rule]=(o[d.rule]||0)+1,o),{}),
  one:drc.filter(d=>d.rule==='ONENETNAME').map(d=>d.net),
  counts:Object.keys(m).length, gnd:m.GND?m.GND.length:0, n69:m['$1N69']||null,
  vbus:(m['VBUS']||[]).slice().sort()};
return log;
