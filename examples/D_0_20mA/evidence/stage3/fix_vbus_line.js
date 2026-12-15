const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const wires=await eda.sch_PrimitiveWire.getAll();
// 找到并删除 U1.4 附近那条把 $1N21 并进来的 VBUS 线（含 380,730 的多段线）
const bad=wires.filter(w=>{
  const L=w.line||[];
  for(let i=0;i<L.length;i+=2){ if(Math.abs(L[i]-380)<0.5&&Math.abs(L[i+1]-730)<0.5) return true; }
  return false;
});
const info=bad.map(w=>({id:w.primitiveId,net:w.net,line:w.line}));
for(const w of bad){ try{ await eda.sch_PrimitiveWire.delete(w.primitiveId); }catch(e){} }
await new Promise(r=>setTimeout(r,1000));
// 重建：U1.4 (380,730) -> (380,765) -> (235,765) -> (235,780)  [235,780 是 C1.2 所在 VBUS 组端点]
const w=await eda.sch_PrimitiveWire.create([380,730,380,765,235,765,235,780],'VBUS');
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
return {deleted:info, newId:w&&w.getState_PrimitiveId?w.getState_PrimitiveId():null,
        vbus:nets['VBUS'], n21:nets['$1N21']||null, netCounts:{GND:nc.GND,VBUS:nc.VBUS,'+3V3':nc['+3V3'],'+12V':nc['+12V']},
        drcCount:drc.length, drcRules:drc.reduce((o,d)=>(o[d.rule]=(o[d.rule]||0)+1,o),{}),
        onenet:drc.filter(d=>d.rule==='ONENETNAME').map(d=>d.net)};
