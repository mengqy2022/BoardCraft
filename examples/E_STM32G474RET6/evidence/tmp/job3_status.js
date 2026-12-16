const r=await eda.pcb_Document.getAutoJobStatus('autoroute-3');
const lines=await eda.pcb_PrimitiveLine.getAll();
return {state:r&&r.state,progress:r&&r.progress,lines:lines?lines.length:0};
