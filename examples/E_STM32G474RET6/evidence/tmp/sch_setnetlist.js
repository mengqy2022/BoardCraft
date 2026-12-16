const S=(await eda.dmt_Schematic.getAllSchematicsInfo()).find(s=>s.name==='Schematic2');
const tab=await eda.dmt_EditorControl.openDocument(S.page[0].uuid);
await eda.dmt_EditorControl.activateDocument(tab);
await new Promise(r=>setTimeout(r,1200));
const nl=__CLI__.args.netlist;
let applied=null,err=null;
try{ applied=await eda.sch_Netlist.setNetlist('JLCEDA',nl,ESCH_NetlistImportNetType.NONE); }catch(e){ err=String(e); }
await eda.sch_Document.save&&await eda.sch_Document.save();
return {applied,err,len:nl.length};
