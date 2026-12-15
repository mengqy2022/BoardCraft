// 例子D 原理图收尾（第七轮）
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const log={};

// ---------- 1) 重建 VBUS 组（之前被 setState_Net('') 破坏，无法改名只能删建） ----------
{
  const wires=await eda.sch_PrimitiveWire.getAll();
  const bad=wires.filter(w=>w.net==='' && w.line && w.line.length>=6 &&
    w.line.some((v,i)=>i%2===0 && (v===380||v===335||v===325)) &&
    w.line.some((v,i)=>i%2===1 && (v===730||v===740||v===780)));
  log.vbusDel=[];
  for(const w of bad){ try{ await eda.sch_PrimitiveWire.delete(w.primitiveId); log.vbusDel.push(w.primitiveId); }catch(e){ log.vbusDel.push('ERR '+String(e).slice(0,60)); } }
  await new Promise(r=>setTimeout(r,900));
  await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});
  // 新建：L1.1(325,780) -> (335,780) -> (335,730) -> U1.4(380,730) -> U1.5(380,740)
  try{
    const w=await eda.sch_PrimitiveWire.create([325,780, 335,780, 335,730, 380,730, 380,740],'VBUS');
    log.vbusNew={ok:!!w,id:w&&w.primitiveId};
  }catch(e){ log.vbusNew={ok:false,err:String(e).slice(0,100)}; }
}

// ---------- 2) 重建 $1N69 组：单根正交折线（无名，避免被 GND 抢占） ----------
{
  const wires=await eda.sch_PrimitiveWire.getAll();
  const old=wires.filter(w=>w.net==='$1N69');
  log.n69Del=[];
  for(const w of old){ try{ await eda.sch_PrimitiveWire.delete(w.primitiveId); log.n69Del.push(w.primitiveId); }catch(e){ log.n69Del.push('ERR '+String(e).slice(0,60)); } }
  await new Promise(r=>setTimeout(r,900));
  await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});
  const path=[990,685, 1020,685, 1020,715, 1035,715, 1035,725, 1020,725, 1020,735, 1035,735];
  try{
    const w=await eda.sch_PrimitiveWire.create(path,'');
    log.n69New={ok:!!w,id:w&&w.primitiveId};
  }catch(e){ log.n69New={ok:false,err:String(e).slice(0,100)}; }
}
await new Promise(r=>setTimeout(r,1500));
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});

// ---------- 3) NC 标记 ----------
const NC=['USB1.B8','USB1.A8','U1.6','U2.4','U3.4','U6.1','U6.2','U6.3','U6.17','U6.18','U6.19','U6.20','U6.21','U6.24','U6.25','U6.26','U6.27','U6.28','U6.30','U6.31','U6.33','U6.34','U6.37','U6.38','U6.39','U6.40','U6.41','U6.42','U6.43','U6.44','U6.47','U6.48','U7.3','SCREW1.1','SCREW2.1','SCREW3.1','SCREW4.1'];
{
  const cs=await eda.sch_PrimitiveComponent.getAll();
  log.nc=[];
  for(const spec of NC){
    const i=spec.lastIndexOf('.');
    const des=spec.slice(0,i), pin=spec.slice(i+1);
    const c=cs.find(x=>x.designator===des);
    if(!c){ log.nc.push({spec,err:'no-comp'}); continue; }
    const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
    const p=(pins||[]).find(x=>String(x.pinNumber||x.number||x.padNumber)===pin);
    if(!p){ log.nc.push({spec,err:'no-pin'}); continue; }
    try{
      await eda.sch_PrimitivePin.modify(p.primitiveId,{noConnected:true});
      log.nc.push({spec,ok:true,pid:p.primitiveId});
    }catch(e){ log.nc.push({spec,err:String(e).slice(0,90)}); }
  }
}
await new Promise(r=>setTimeout(r,1500));
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});

// ---------- 4) 结果 ----------
const nl=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const m={};
for(const uid of Object.keys(nl.components)){
  const c=nl.components[uid]; const des=(c.props&&c.props.Designator)||uid;
  const pm=c.pinInfoMap||{};
  for(const pn of Object.keys(pm)){ const i=pm[pn]; (m[i&&i.net?i.net:'']=m[i&&i.net?i.net:'']||[]).push(des+'.'+pn); }
}
const drc=await eda.sch_Drc.check(true,false,true);
log.result={nets:Object.keys(m).length, gnd:(m['GND']||[]).length, vbus:(m['VBUS']||[]).sort(),
  nc:(m['']||[]).length,
  drc:{count:drc.length,rules:drc.reduce((o,d)=>(o[d.rule]=(o[d.rule]||0)+1,o),{}),
    one:drc.filter(d=>d.rule==='ONENETNAME').map(d=>d.net),
    attr:drc.filter(d=>d.rule==='ATTRMATCHCODE').map(d=>(d.primitives||[]).map(p=>p.name))}};
return log;
