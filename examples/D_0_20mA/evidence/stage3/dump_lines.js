const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const lines=(await eda.pcb_PrimitiveLine.getAll()).map(l=>({id:l.primitiveId,net:l.net,layer:l.layer,sx:l.startX,sy:l.startY,ex:l.endX,ey:l.endY,w:l.lineWidth}));
const vias=(await eda.pcb_PrimitiveVia.getAll()).map(v=>({id:v.primitiveId,net:v.net,x:v.x,y:v.y,h:v.holeSize||v.hole,d:v.diameter||v.d}));
const pours=(await eda.pcb_PrimitivePour.getAll()).map(p=>({id:p.primitiveId,net:p.net,layer:p.layer,name:p.name}));
return {lines,vias,pours};
