const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const IDS=['87b63ca1e503a07c','fe36a40bc997efb4','559ec9239aca1e96','cb533c3b30a9d9db','28d042e7b9e81740','358832d5ff10a939','da5b9eb83b0f5db9'];
let wires=await eda.sch_PrimitiveWire.getAll();
const before=IDS.map(id=>{const w=wires.find(x=>x.primitiveId===id); return {id, net:w?w.net:'(missing)'};});
let ok=0; const fail=[];
for(const id of IDS){
  try{
    const o=await eda.sch_PrimitiveWire.get(id);
    if(!o){ fail.push(id+':missing'); continue; }
    o.setState_Net('');
    await o.done();
    ok++;
  }catch(e){ fail.push(id+':'+String(e).slice(0,60)); }
}
await new Promise(r=>setTimeout(r,1200));
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});
wires=await eda.sch_PrimitiveWire.getAll();
const after=IDS.map(id=>{const w=wires.find(x=>x.primitiveId===id); return {id, net:w?w.net:'(missing)'};});
const drc=await eda.sch_Drc.check(true,false,true);
const nl=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const res={};
for(const uid of Object.keys(nl.components)){
  const c=nl.components[uid]; const des=c.props&&c.props.Designator;
  const pm=c.pinInfoMap||{};
  for(const pn of Object.keys(pm)){ const info=pm[pn]; if(info&&info.net) res[(des||uid)+'.'+pn]=info.net; }
}
const nc={}; for(const v of Object.values(res)) nc[v]=(nc[v]||0)+1;
return {before, ok, fail, after, drcCount:drc.length, drcRules:drc.reduce((o,d)=>(o[d.rule]=(o[d.rule]||0)+1,o),{}),
        onenet:drc.filter(d=>d.rule==='ONENETNAME').map(d=>d.net), netCounts:{GND:nc.GND,'+3V3':nc['+3V3'],'+12V':nc['+12V'],VBUS:nc.VBUS}};
