const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cur=await eda.dmt_Project.getCurrentProjectInfo();
const ident={projectId:cur.uuid,schematicName:'Schematic2',pageName:'P1'};
const drc=await eda.sch_Drc.check(true,false,true);
const floatGroups=(drc||[]).filter(g=>g.rule==='CHECKFLOATPIN');
const pinIds=[];
for(const g of floatGroups) for(const p of (g.primitives||[])) pinIds.push(p.primitiveId);
let ok=0,fail=[];
for(const pid of pinIds){
  try{ const r=await eda.sch_SourcePin.setNoConnect({...ident,pinId:pid,noConnect:true}); if(r&&r.ok)ok++; else fail.push(pid+':'+(r?.error?.code||'false')); }
  catch(e){ fail.push(pid+':'+String(e).slice(0,40)); }
}
const all=await eda.sch_PrimitiveAttribute.getAll();
const outside=(drc||[]).filter(g=>g.rule==='OBJECTOUTSIDESHEET');
let moved=0;
for(const g of outside){ for(const p of (g.primitives||[])){
  const a=(all||[]).find(x=>x.getState_PrimitiveId()===p.primitiveId);
  if(a){ try{ a.setState_X(150); a.setState_Y(100); await a.done(); moved++; }catch(e){} }
}}
await new Promise(r=>setTimeout(r,1200));
const drc2=await eda.sch_Drc.check(true,false,true);
const byRule={}; for(const g of (drc2||[])) byRule[g.rule]=(byRule[g.rule]||0)+1;
return {pinIds:pinIds.length,ok,fail:fail.slice(0,10),moved,drcAfter:(drc2||[]).length,byRule};
