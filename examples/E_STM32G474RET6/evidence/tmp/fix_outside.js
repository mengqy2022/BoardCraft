const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const drc=await eda.sch_Drc.check(true,false,true);
const out=(drc||[]).filter(g=>g.rule==='OBJECTOUTSIDESHEET');
const ids=[]; for(const g of out) for(const p of (g.primitives||[])) ids.push(p.primitiveId);
// 尝试对每种图元类型查找并修改坐标
let moved=0,info=[];
for(const pid of ids){
  for(const [name,api] of [['text',eda.sch_PrimitiveText],['attr',eda.sch_PrimitiveAttribute],['wire',eda.sch_PrimitiveWire]]){
    try{
      const all=await api.getAll();
      const o=(all||[]).find(x=>x.getState_PrimitiveId()===pid);
      if(o){ info.push({pid,type:name,x:o.getState_X&&o.getState_X(),y:o.getState_Y&&o.getState_Y()});
        if(o.setState_X){o.setState_X(400);o.setState_Y(120);await o.done();moved++;}
        break; }
    }catch(e){}
  }
}
await new Promise(r=>setTimeout(r,800));
const drc2=await eda.sch_Drc.check(true,false,true);
const byRule={}; for(const g of (drc2||[])) byRule[g.rule]=(byRule[g.rule]||0)+1;
return {ids,info,moved,byRule};
