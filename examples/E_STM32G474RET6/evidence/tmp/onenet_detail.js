const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const drc=await eda.sch_Drc.check(true,false,true);
const one=(drc||[]).filter(g=>g.rule==='ONENETNAME');
const first=one.slice(0,3).map(g=>JSON.parse(JSON.stringify(g)));
// 区分 net 字段的网名数量
const counts={}; for(const g of one){ const n=g.net||''; const parts=n.split('、'); counts[parts.length]=(counts[parts.length]||0)+1; }
return {total:one.length,netPartCounts:counts,first};
