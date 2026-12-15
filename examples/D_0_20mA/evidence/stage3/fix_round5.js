// 例子D 原理图收尾修复：
//  (A) 对照实验：删除 3 根 $1N69 短桩后网表如何变化
//  (B) 按原工程几何重建 $1N69 网（Q1.3 / R8.2 / R9.2）
//  (C) 把 6 个悬空引脚接入目标网络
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
const watch=['Q1.3','R8.2','R9.2','D1.2','L1.2','U1.3','C1.2','C5.2','U1.5','U1.1','U1.4','R3.1','R4.2','L1.1'];
const snap=(m)=>{ const o={}; for(const k of Object.keys(m)) o[k]=m[k].length; return o; };
const pick=(m)=>{ const o={}; for(const k of Object.keys(m)){ const hit=m[k].filter(x=>watch.includes(x)); if(hit.length) o[k]=hit.sort(); } return o; };

const log={};

// ---------- A) 删除 $1N69 短桩前的网表 ----------
let wires=await eda.sch_PrimitiveWire.getAll();
const n69=wires.filter(w=>w.net==='$1N69');
log.n69Before=n69.map(w=>({id:w.primitiveId,line:w.line}));
let m0=await netsOf();
log.before={counts:Object.keys(m0).length,gnd:m0.GND?m0.GND.length:0,pick:pick(m0)};

for(const w of n69){
  try{ await eda.sch_PrimitiveWire.delete(w.primitiveId); log.del=(log.del||0)+1; }
  catch(e){ (log.delFail=log.delFail||[]).push(String(e).slice(0,80)); }
}
await new Promise(r=>setTimeout(r,1200));
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});
let m1=await netsOf();
log.afterDelete={counts:Object.keys(m1).length,gnd:m1.GND?m1.GND.length:0,pick:pick(m1)};

// ---------- B) 按原工程几何重建 $1N69 ----------
let rB=null;
try{
  const w=await eda.sch_PrimitiveWire.create(
    [1035,735, 1035,725, 1020,725, 1020,685, 990,685, 1035,715, 1035,725], '$1N69');
  rB={ok:!!w, id:w&&w.primitiveId};
}catch(e){ rB={ok:false,err:String(e).slice(0,120)}; }
await new Promise(r=>setTimeout(r,1200));
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});
let m2=await netsOf();
log.afterN69={create:rB,counts:Object.keys(m2).length,gnd:m2.GND?m2.GND.length:0,pick:pick(m2)};

// ---------- C) 6 个悬空引脚接网 ----------
const JOBS=[
  {lab:'D1.2+L1.2 -> $1N18', line:[380,780, 365,780], net:'$1N18'},
  {lab:'U1.3 -> $1N192',    line:[310,730, 300,730], net:'$1N192'},
  {lab:'C1.2 -> VBUS',      line:[235,780, 235,785], net:'VBUS'},
  {lab:'C5.2 -> VBUS',      line:[255,630, 265,630], net:'VBUS'},
  {lab:'U1.5 -> VBUS',      line:[380,740, 380,730], net:'VBUS'},
];
log.jobs=[];
for(const j of JOBS){
  try{
    const w=await eda.sch_PrimitiveWire.create(j.line,j.net);
    log.jobs.push({lab:j.lab,ok:!!w,id:w&&w.primitiveId});
  }catch(e){ log.jobs.push({lab:j.lab,ok:false,err:String(e).slice(0,120)}); }
}
await new Promise(r=>setTimeout(r,1500));
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});
const m3=await netsOf();
log.final={counts:Object.keys(m3).length,gnd:m3.GND?m3.GND.length:0,pick:pick(m3)};
const drc=await eda.sch_Drc.check(true,false,true);
log.drc={count:drc.length,rules:drc.reduce((o,d)=>(o[d.rule]=(o[d.rule]||0)+1,o),{}),
  one:drc.filter(d=>d.rule==='ONENETNAME').map(d=>d.net),
  float:drc.filter(d=>d.rule==='CHECKFLOATPIN').map(d=>d.designator+'.'+d.name)};
return log;
