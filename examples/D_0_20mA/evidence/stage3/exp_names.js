// 对照实验 + 修复
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);

const netOf=async(des,pin)=>{
  const nl=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
  for(const uid of Object.keys(nl.components)){
    const c=nl.components[uid]; const d=(c.props&&c.props.Designator)||uid;
    if(d!==des) continue;
    const i=(c.pinInfoMap||{})[pin];
    return i?(i.net||''):'(no-pin)';
  }
  return '(no-comp)';
};
const log={exp:[], fixes:{}};

// ---------- 实验：同一个引脚(R8.2 @990,685)，不同网名 ----------
const TESTS=[['ZZA1','自定义名'],['$1N69','原工程自动名'],['','空名(自动分配)']];
for(const [nm,desc] of TESTS){
  let w=null;
  try{ w=await eda.sch_PrimitiveWire.create([990,685,1000,685],nm); }
  catch(e){ log.exp.push({nm,desc,createErr:String(e).slice(0,80)}); continue; }
  await new Promise(r=>setTimeout(r,900));
  await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});
  const n=await netOf('R8','2');
  log.exp.push({nm,desc,id:w&&w.primitiveId,netAfter:n});
  if(w&&w.primitiveId){ try{ await eda.sch_PrimitiveWire.delete(w.primitiveId); }catch(e){} }
  await new Promise(r=>setTimeout(r,700));
  await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});
}

// ---------- 修复1：把被清空网名的 VBUS 组重新命名为 VBUS ----------
{
  const wires=await eda.sch_PrimitiveWire.getAll();
  const target=wires.find(w=>w.net==='' && JSON.stringify(w.line).includes('380'));
  log.fixes.vbusTarget=target?{id:target.primitiveId,line:target.line}:null;
  if(target){
    try{
      const o=await eda.sch_PrimitiveWire.get(target.primitiveId);
      o.setState_Net('VBUS'); await o.done();
      log.fixes.vbusRename='ok';
    }catch(e){ log.fixes.vbusRename=String(e).slice(0,100); }
  }
}
await new Promise(r=>setTimeout(r,1200));
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});
log.afterVbus={r82:await netOf('R8','2'), l11:await netOf('L1','1'), u14:await netOf('U1','4'), u15:await netOf('U1','5')};
return log;
