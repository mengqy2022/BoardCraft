// activate schematic then read netlist
const P=(await eda.dmt_Schematic.getAllSchematicsInfo())[0];
const page=P.page[0];
const tab=await eda.dmt_EditorControl.openDocument(page.uuid);
await eda.dmt_EditorControl.activateDocument(tab);
await new Promise(r=>setTimeout(r,1500));
const n=await eda.sch_Netlist.getNetlist();
return {type:typeof n,isArr:Array.isArray(n),len:(n&&n.length)||0,sample:JSON.stringify(n).slice(0,600)};
