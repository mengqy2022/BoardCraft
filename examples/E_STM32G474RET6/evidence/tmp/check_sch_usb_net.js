// switch to schematic tab, query source netlist region or pin nets
const P=(await eda.dmt_Schematic.getAllSchematicsInfo())[0];
const tab=await eda.dmt_EditorControl.openDocument(P.page[0].uuid);
await eda.dmt_EditorControl.activateDocument(tab);
await new Promise(r=>setTimeout(r,1000));
const out={};
// try sch_SourceNetlist region query
try{
  const n=await eda.sch_SourceNetlist.getNetlistInRegion({projectId:(await eda.dmt_Project.getCurrentProjectInfo()).uuid,schematicName:P.name,pageName:P.page[0].name});
  out.regionNet=n&&JSON.parse(JSON.stringify(n));
}catch(e){out.err1=String(e).slice(0,150);}
return out;
