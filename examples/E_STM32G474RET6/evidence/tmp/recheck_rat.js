await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,2500));
const rats=await eda.pcb_Document.getRatlines();
return {count:rats?rats.length:0};
