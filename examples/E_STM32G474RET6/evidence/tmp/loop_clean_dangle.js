const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const rounds=[];
for(let i=0;i<8;i++){
  const drc=await eda.sch_Drc.check(true,false,true);
  const dan=(drc||[]).filter(g=>g.rule==='SHOWDANDLING');
  if(!dan.length){ rounds.push({i,dangle:0}); break; }
  let d=0;
  for(const g of dan) for(const p of (g.primitives||[])){ try{await eda.sch_PrimitiveWire.delete(p.primitiveId);d++;}catch(e){} }
  rounds.push({i,dangle:dan.length,deleted:d});
  await new Promise(r=>setTimeout(r,500));
}
await eda.sch_Document.save();
await new Promise(r=>setTimeout(r,800));
const drc2=await eda.sch_Drc.check(true,false,true);
const byRule={};for(const g of (drc2||[]))byRule[g.rule]=(byRule[g.rule]||0)+1;
const passed=await eda.sch_Drc.check(true,false,false);
const txt=await eda.sch_Netlist.getNetlist('Protel2');
return {rounds,finalByRule:byRule,finalTotal:(drc2||[]).length,strictPassed:passed,netlistLen:(txt||'').length};
