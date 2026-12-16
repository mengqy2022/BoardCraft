const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const drc=await eda.sch_Drc.check(true,false,true);
const ids=[]; for(const g of (drc||[]).filter(g=>g.rule==='OBJECTOUTSIDESHEET')) for(const p of (g.primitives||[])) ids.push(p.primitiveId);
let del=0;
for(const pid of ids){ try{ await eda.sch_PrimitiveWire.delete(pid); del++; }catch(e){} }
// OSC_IN 引脚在 U5.5 (85,565)、X1.1 (40,170)、C17.1 (25,120) —— 出界的是 X1.1 引出线 x-25=15 到左边框，重画在界内
await new Promise(r=>setTimeout(r,600));
const made=[];
for(const [x,y,n] of [[40,170,'OSC_IN'],[65,170,'OSC_IN']]){
  try{ await eda.sch_PrimitiveWire.create([[x,y,x+20,y]],n); made.push([x,y]); }catch(e){}
}
await new Promise(r=>setTimeout(r,1000));
const drc2=await eda.sch_Drc.check(true,false,true);
const byRule={}; for(const g of (drc2||[])) byRule[g.rule]=(byRule[g.rule]||0)+1;
return {deleted:del,made,byRule};
