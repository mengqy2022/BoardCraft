const S=(await eda.dmt_Schematic.getAllSchematicsInfo()).find(s=>s.name==='Schematic2');
const tab=await eda.dmt_EditorControl.openDocument(S.page[0].uuid);
await eda.dmt_EditorControl.activateDocument(tab);
await new Promise(r=>setTimeout(r,1200));
let ok=null,err=null;
try{ ok=await eda.sch_Document.importChanges(true); }catch(e){err=String(e);}
await new Promise(r=>setTimeout(r,1500));
const n=await eda.sch_Netlist.getNetlist();
const o=n&&JSON.parse(n);
const counts={};
for(const cid in (o&&o.components||{})) for(const pi in (o.components[cid].pinInfoMap||{})){
  const net=o.components[cid].pinInfoMap[pi].net||''; counts[net]=(counts[net]||0)+1;
}
return {ok,err,compCount:o&&Object.keys(o.components).length,topNets:Object.entries(counts).sort((a,b)=>b[1]-a[1]).slice(0,8)};
