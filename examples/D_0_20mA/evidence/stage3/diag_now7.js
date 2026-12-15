const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const nl=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const m={};
for(const uid of Object.keys(nl.components)){
  const c=nl.components[uid]; const des=(c.props&&c.props.Designator)||uid;
  const pm=c.pinInfoMap||{};
  for(const pn of Object.keys(pm)){ const i=pm[pn]; (m[i&&i.net?i.net:'']=m[i&&i.net?i.net:'']||[]).push(des+'.'+pn); }
}
const wires=await eda.sch_PrimitiveWire.getAll();
const wlist=wires.map(w=>({id:w.primitiveId,net:w.net,line:w.line}));
const drc=await eda.sch_Drc.check(true,false,true);
return {nets:m, counts:Object.keys(m).length, wires:wlist,
  drc:{count:drc.length,rules:drc.reduce((o,d)=>(o[d.rule]=(o[d.rule]||0)+1,o),{}),list:drc}};
