const r=await eda.pcb_Document.getAutoJobStatus('autoroute-2');
const lines=await eda.pcb_PrimitiveLine.getAll();
const vias=await eda.pcb_PrimitiveVia.getAll();
return {state:r.state,progress:r.progress,lines:lines?lines.length:0,vias:vias?vias.length:0};
