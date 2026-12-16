const K=39.3701;
const P=(await eda.dmt_Pcb.getAllPcbsInfo()).find(p=>p.name==='PCB2')||(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const sysUuid=await eda.lib_LibrariesList.getSystemLibraryUuid();
const devs=await eda.lib_Device.searchByProperties({supplierId:'C'},undefined,undefined,undefined,1,1).catch(()=>null);
// 直接搜 M3 器件
const found=await eda.lib_Device.search('M3');
const m3=(found||[]).find(d=>d.name==='M3')||(found||[])[0];
if(!m3) return {error:'M3 not found',sample:(found||[]).slice(0,5).map(d=>d.name)};
const POS=[['SCREW1',3,67],['SCREW2',42,67],['SCREW3',3,3],['SCREW4',42,3]];
const log=[];
for(const [des,xm,ym] of POS){
  try{
    const c=await eda.pcb_PrimitiveComponent.create({libraryUuid:m3.libraryUuid||sysUuid,uuid:m3.uuid},1,xm*K,ym*K,0,true);
    if(c){ c.setState_Designator(des); await c.done(); log.push(des+':ok'); }
    else log.push(des+':null');
  }catch(e){log.push(des+':ERR '+String(e).slice(0,60));}
}
await eda.pcb_Document.save();
return {m3:{name:m3.name,uuid:m3.uuid,lib:m3.libraryUuid},log,total:(await eda.pcb_PrimitiveComponent.getAll()||[]).length};
