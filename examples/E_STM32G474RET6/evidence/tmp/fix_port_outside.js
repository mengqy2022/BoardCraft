const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const drc=await eda.sch_Drc.check(true,false,true);
const out=[];for(const g of (drc||[]).filter(g=>g.rule==='OBJECTOUTSIDESHEET'))for(const p of (g.primitives||[]))out.push(p.primitiveId);
const comps=await eda.sch_PrimitiveComponent.getAll();
let moved=0,info=[];
for(const pid of out){
  const c=(comps||[]).find(x=>x.getState_PrimitiveId()===pid);
  if(!c)continue;
  let x=c.getState_X(),y=c.getState_Y();
  const nx=Math.max(30,Math.min(1140,x)), ny=Math.max(30,Math.min(790,y));
  info.push({pid,net:c.getState_Name(),x,y,nx,ny});
  try{ c.setState_X(nx);c.setState_Y(ny);await c.done();moved++; }catch(e){}
}
await new Promise(r=>setTimeout(r,1200));
const drc2=await eda.sch_Drc.check(true,false,true);
const byRule={};for(const g of (drc2||[]))byRule[g.rule]=(byRule[g.rule]||0)+1;
return {outCount:out.length,moved,info,byRule};
