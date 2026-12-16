const pcbs=await eda.dmt_Pcb.getAllPcbsInfo();
const schs=await eda.dmt_Schematic.getAllSchematicsInfo();
let pcbTab=null,schTab=null;
try{
  const P=pcbs.find(p=>p.name==='PCB2')||pcbs[0];
  pcbTab=await eda.dmt_EditorControl.openDocument(P.uuid);
}catch(e){}
try{
  const S=schs.find(s=>s.name==='Schematic2')||schs[0];
  schTab=await eda.dmt_EditorControl.openDocument(S.page[0].uuid);
}catch(e){}
return {pcbs:pcbs.map(p=>({name:p.name,uuid:p.uuid})),schs:schs.map(s=>({name:s.name,pages:s.page.map(p=>p.uuid)})),pcbTab,schTab};
