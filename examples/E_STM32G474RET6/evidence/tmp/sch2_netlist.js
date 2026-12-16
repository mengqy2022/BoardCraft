const S=(await eda.dmt_Schematic.getAllSchematicsInfo()).find(s=>s.name==='Schematic2');
const pg=S.page[0];
const tab=await eda.dmt_EditorControl.openDocument(pg.uuid);
await eda.dmt_EditorControl.activateDocument(tab);
await new Promise(r=>setTimeout(r,1500));
const n=await eda.sch_Netlist.getNetlist();
return n;
