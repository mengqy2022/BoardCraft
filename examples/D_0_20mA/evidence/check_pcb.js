const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const drc=await eda.pcb_Drc.check(true,false,true);
const comps=await eda.pcb_PrimitiveComponent.getAll();
const lines=await eda.pcb_PrimitiveLine.getAll();
const vias=await eda.pcb_PrimitiveVia.getAll();
return {drc:drc,counts:{components:comps?comps.length:null,lines:lines?lines.length:null,vias:vias?vias.length:null}};
