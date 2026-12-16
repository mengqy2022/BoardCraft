// activate schematic2 -> get netlist; activate pcb -> get netlist
const S=(await eda.dmt_Schematic.getAllSchematicsInfo()).find(s=>s.name==='Schematic2');
const st=await eda.dmt_EditorControl.openDocument(S.page[0].uuid);
await eda.dmt_EditorControl.activateDocument(st);
await new Promise(r=>setTimeout(r,1200));
const sch=await eda.sch_Netlist.getNetlist();
const P=(await eda.dmt_Pcb.getAllPcbsInfo()).find(p=>p.name==='PCB2');
const pt=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(pt);
await new Promise(r=>setTimeout(r,1200));
const pcb=await eda.pcb_Net.getNetlist();
return {sch,pcb:Array.isArray(pcb)?pcb[pcb.length-1]:pcb};
