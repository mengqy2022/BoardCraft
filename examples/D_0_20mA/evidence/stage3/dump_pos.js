const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const comps=await eda.pcb_PrimitiveComponent.getAll();
return comps.map(c=>({des:c.designator,x:c.x,y:c.y,layer:c.layer,rot:c.rotation,uid:c.uniqueId,fp:(c.getState?c.getState_Footprint():null)}));
