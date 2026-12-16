const P=(await eda.dmt_Schematic.getAllSchematicsInfo())[0];
const tab=await eda.dmt_EditorControl.openDocument(P.page[0].uuid);
await eda.dmt_EditorControl.activateDocument(tab);
await new Promise(r=>setTimeout(r,1200));
const n=await eda.sch_Netlist.getNetlist();
return n;
