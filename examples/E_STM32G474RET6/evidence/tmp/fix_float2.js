const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cur=await eda.dmt_Project.getCurrentProjectInfo();
const ident={projectId:cur.uuid,schematicName:'Schematic2',pageName:'P1'};
const drc=await eda.sch_Drc.check(true,false,true);
const pinIds=[];
for(const g of (drc||[]).filter(g=>g.rule==='CHECKFLOATPIN')) for(const p of (g.primitives||[])) pinIds.push(p.primitiveId);
// pinId 形如 xxx-e20，器件 primitiveId 为 xxx（去掉 -eNN 后缀）
let ok=0,fail=[];
for(const pid of pinIds){
  const compId=pid.replace(/-e\d+$/,'');
  try{ const r=await eda.sch_SourcePin.setNoConnect({...ident,primitiveId:compId,pinId:pid,noConnect:true}); if(r&&r.ok)ok++; else fail.push(pid+':'+(r?.error?.code||'false')); }
  catch(e){ fail.push(pid+':'+String(e).slice(0,50)); }
}
await new Promise(r=>setTimeout(r,1200));
const drc2=await eda.sch_Drc.check(true,false,true);
const byRule={}; for(const g of (drc2||[])) byRule[g.rule]=(byRule[g.rule]||0)+1;
return {pinIds:pinIds.length,ok,fail:fail.slice(0,8),byRule};
