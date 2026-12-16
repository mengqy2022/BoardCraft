// 修复器件重叠：拉开 R11/R12 与功能电阻区拥挤器件
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
// 目标位号 -> 新坐标（拉大间距）
const pos={R11:[540,190],R12:[600,190],R10:[480,190],R8:[420,190],R14:[480,560],R9:[420,560],R13:[680,230],R15:[760,230]};
const comps=await eda.sch_PrimitiveComponent.getAll();
let moved=0;
for(const c of (comps||[])){
  const d=c.getState_Designator&&c.getState_Designator();
  if(pos[d]){ try{ c.setState_X(pos[d][0]);c.setState_Y(pos[d][1]);await c.done();moved++; }catch(e){} }
}
await eda.sch_Document.save();
await new Promise(r=>setTimeout(r,1000));
const drc=await eda.sch_Drc.check(true,false,true);
const byRule={},byType={};for(const g of (drc||[])){byRule[g.rule]=(byRule[g.rule]||0)+1;byType[g.type]=(byType[g.type]||0)+1;}
return {moved,byRule,byType,total:(drc||[]).length};
