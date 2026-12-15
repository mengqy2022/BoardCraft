const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const T=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(T);
const NETS=["$1N100","$1N102","$1N128","$1N134","$1N147","$1N150","$1N166","$1N30","$1N35","$1N42","$1N77","$1N78","$1N80","$1N83","$1N86","$1N91","$1N94","$1N95","$1N96","+12V","+3V3","GND","GP_FB","IN+","IN-","NRST","OSC_IN","OSC_OUT","PA0","PA1","PA10","PA13","PA14","PA2","PA3","PA4","PA5","PA9","PB10","PB11","PB6","PB7","USB_D+","USB_D-"];
const R=[];
for(const n of NETS){
  const job=await eda.pcb_Document.startAutoRouting({
    optimization:2, existingPrimitiveMode:'keep',
    engineConfig:{grid:{pitch:10},rules:{clearance:6,width:8,via:{d:20,h:10}},
      layers:[{id:1,dir:'V'},{id:2,dir:'H'}],
      classes:[{name:'N',nets:[n],width:8,priority:1}],rounds:4,pfPasses:4,keepExisting:true}
  });
  for(let i=0;i<200;i++){
    const s=await eda.pcb_Document.getAutoJobStatus(job.jobId);
    if(s.state==='completed'||s.state==='failed'||s.state==='cancelled'){R.push({n:n,state:s.state});break;}
    await new Promise(r=>setTimeout(r,50));
  }
}
return {nets:NETS.length,done:R.length,failed:R.filter(x=>x.state!=='completed'),lines:(await eda.pcb_PrimitiveLine.getAll()).length,vias:(await eda.pcb_PrimitiveVia.getAll()).length};
