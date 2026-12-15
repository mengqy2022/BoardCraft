const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const lines=await eda.pcb_PrimitiveLine.getAll();
const vias=await eda.pcb_PrimitiveVia.getAll();
const pours=await eda.pcb_PrimitivePour.getAll();
let dl=0,dv=0,dp=0;
for(const o of lines||[]){const r=await eda.pcb_PrimitiveLine.delete(o.primitiveId||o.getState_PrimitiveId());if(r)dl++;}
for(const o of vias||[]){const r=await eda.pcb_PrimitiveVia.delete(o.primitiveId||o.getState_PrimitiveId());if(r)dv++;}
for(const o of pours||[]){const r=await eda.pcb_PrimitivePour.delete(o.primitiveId||o.getState_PrimitiveId());if(r)dp++;}
return {lines:lines?lines.length:0,dl,vias:vias?vias.length:0,dv,pours:pours?pours.length:0,dp};
