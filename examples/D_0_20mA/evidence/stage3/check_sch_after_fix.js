const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const nl=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const res={};
for(const [uid,c] of Object.entries(nl.components)){
  const des=c.props&&c.props.Designator;
  for(const [pn,info] of Object.entries(c.pinInfoMap||{})) if(info&&info.net) res[(des||uid)+'.'+pn]=info.net;
}
const byNet={};
for(const [k,v] of Object.entries(res)) (byNet[v]=byNet[v]||[]).push(k);
const drc=await eda.sch_Drc.check(true,false,true);
return {nets:byNet, netCount:Object.keys(byNet).length, drc, drcRules:drc.reduce((o,d)=>(o[d.rule]=(o[d.rule]||0)+1,o),{}), drcTypes:drc.reduce((o,d)=>(o[d.type]=(o[d.type]||0)+1,o),{})};
