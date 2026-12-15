const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const wires=await eda.sch_PrimitiveWire.getAll();
// 删除两个短接的 GND 支线，改走 SW 引脚 -> GND 符号
const DEL=['59a5578c9d687112','d1890070160c8265'];
for(const id of DEL){ try{ await eda.sch_PrimitiveWire.delete(id); }catch(e){} }
// SW1: pin3 (415,470) -> GND flag (425,470)  [原本已直连，只是多了中点]
// SW4: pin3 (520,400) -> GND flag (530,400)
const NEW=[[415,470,425,470,'GND'],[520,400,530,400,'GND']];
let ok=0,fail=[];
for(const [x1,y1,x2,y2,net] of NEW){
  try{ const w=await eda.sch_PrimitiveWire.create([x1,y1,x2,y2],net); if(w){ok++;} }catch(e){fail.push(String(e).slice(0,60));}
}
await new Promise(r=>setTimeout(r,1200));
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:120000});
const drc=await eda.sch_Drc.check(true,false,true);
const nl=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const res={};
for(const [uid,c] of Object.entries(nl.components)){
  const des=c.props&&c.props.Designator;
  for(const [pn,info] of Object.entries(c.pinInfoMap||{})) if(info&&info.net) res[(des||uid)+'.'+pn]=info.net;
}
const sw={};
for(const d of ['SW1','SW2','SW3','SW4']){
  sw[d]=[1,2,3,4].map(p=>d+'.'+p+'='+(res[d+'.'+p]||'(EMPTY)'));
}
const nc={}; for(const v of Object.values(res)) nc[v]=(nc[v]||0)+1;
return {ok,fail, drcCount:drc.length, drcRules:drc.reduce((o,d)=>(o[d.rule]=(o[d.rule]||0)+1,o),{}),
        onenet:drc.filter(d=>d.rule==='ONENETNAME').map(d=>d.net), sw, netCounts:{GND:nc.GND,'+3V3':nc['+3V3'],'+12V':nc['+12V'],VBUS:nc.VBUS}};
