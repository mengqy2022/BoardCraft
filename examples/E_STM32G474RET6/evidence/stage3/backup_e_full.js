const _pcbs=await eda.dmt_Pcb.getAllPcbsInfo();
const P=_pcbs.find(p=>p.name==='PCB2')||_pcbs[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,700));
const J=o=>JSON.parse(JSON.stringify(o));
const g=async f=>(await f())||[];
const components=(await g(()=>eda.pcb_PrimitiveComponent.getAll())).map(J);
const lines=(await g(()=>eda.pcb_PrimitiveLine.getAll())).map(J);
const vias=(await g(()=>eda.pcb_PrimitiveVia.getAll())).map(J);
const pours=(await g(()=>eda.pcb_PrimitivePour.getAll())).map(J);
const polylines=(await g(()=>eda.pcb_PrimitivePolyline.getAll())).map(J);
const pads=(await g(()=>eda.pcb_PrimitivePad.getAll())).map(J);
return {pcb:J(P),TAB,components,lines,vias,pours,polylines,pads,
        counts:{components:components.length,lines:lines.length,vias:vias.length,pours:pours.length,polylines:polylines.length,pads:pads.length}};
