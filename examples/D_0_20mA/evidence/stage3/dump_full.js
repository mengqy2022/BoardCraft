const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const lines=(await eda.pcb_PrimitiveLine.getAll()).map(l=>({id:l.primitiveId,net:l.net,layer:l.layer,sx:l.startX,sy:l.startY,ex:l.endX,ey:l.endY,w:l.lineWidth}));
const vias=(await eda.pcb_PrimitiveVia.getAll()).map(v=>({id:v.primitiveId,net:v.net,x:v.x,y:v.y,h:v.holeSize||v.hole,d:v.diameter||v.d,keys:Object.keys(v)}));
const comps=await eda.pcb_PrimitiveComponent.getAll();
const pads=[];
for(const c of comps){
  const ps=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  for(const p of (ps||[])) pads.push({des:c.designator,pad:String(p.padNumber||p.number||p.pinNumber),net:p.net,x:p.x,y:p.y,layer:p.layer,shape:p.shape,size:p.size||p.width});
}
return {lines,vias,pads};
