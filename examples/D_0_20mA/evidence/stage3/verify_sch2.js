const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const drc=await eda.sch_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
let items=0; const detail=[];
for(const g of arr){ const its=g&&g.list; if(!Array.isArray(its))continue;
  for(const it of its){ const l=it&&it.list; const n=(Array.isArray(l)?l.length:0); items+=n;
    if(n){ const first=(l[0]||{}); detail.push({g:g.name,sub:it.name,n,o1:(first.obj1&&first.obj1.suffix)||'',o2:(first.obj2&&first.obj2.suffix)||''}); } } }
const nl=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const m={};
for(const uid of Object.keys(nl.components)){
  const c=nl.components[uid]; const des=(c.props&&c.props.Designator)||uid;
  const pm=c.pinInfoMap||{};
  for(const pn of Object.keys(pm)){ const i=pm[pn]; const k=(i&&i.net)?i.net:''; (m[k]=m[k]||[]).push(des+'.'+pn); }
}
const netNames=Object.keys(m).filter(k=>k);
let pins=0; for(const k of netNames) pins+=m[k].length;
const wires=(await eda.sch_PrimitiveWire.getAll()).length;
return {drcGroups:arr.length,drcItems:items,detail,
  schNets:netNames.length,schPins:pins,components:Object.keys(nl.components).length,wires,
  ncPins:m['']?m[''].length:0};
