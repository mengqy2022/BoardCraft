const P=(await eda.dmt_Pcb.getAllPcbsInfo()).find(p=>p.name==='PCB2')||(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await eda.pcb_Document.save();
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,1000));
const rats=(await eda.pcb_Document.getRatlines());
const drc=await eda.pcb_Drc.check(true,false,true);
const byRule={},byType={};
const arr=Array.isArray(drc)?drc:(drc&&drc.violations)||[];
for(const g of arr){const r=g.rule||g.type;byRule[r]=(byRule[r]||0)+1;byType[g.type]=(byType[g.type]||0)+1;}
return {ratlines:rats?rats.length:0,drcType:typeof drc,drcTotal:arr.length,byRule,byType,drcRaw:JSON.stringify(drc).slice(0,600)};
