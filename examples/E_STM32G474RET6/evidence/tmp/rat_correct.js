await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,2000));
const r=await eda.pcb_Document.getRatlines({limit:200});
return {total:r&&r.total,items:r&&r.items?r.items.length:0,hasMore:r&&r.hasMore,sample:r&&r.items?JSON.parse(JSON.stringify(r.items)).slice(0,5):[]};
