const pcbs=await eda.dmt_Pcb.getAllPcbsInfo();
const schs=await eda.dmt_Schematic.getAllSchematicsInfo();
const pcbId=pcbs.find(p=>p.name==='PCB2').uuid;
const schId=(schs.find(s=>s.name==='Schematic2')||schs[0]).page[0].uuid;
let diff=null,err=null;
try{ diff=await eda.sys_Tool.netlistComparison(schId,pcbId); }catch(e){err=String(e);}
return {pcbId,schId,err,diffCount:diff&&diff.length,diff:diff&&JSON.parse(JSON.stringify(diff)).slice(0,30)};
