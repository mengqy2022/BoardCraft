const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const drc=await eda.pcb_Drc.check(true,false,true);
const det=[];
for(const g of drc){ for(const it of (g.list||[])){ for(const e of (it.list||[])){ const ed=(e.explanation||{}).errData||{};
  det.push({g:g.name,t:e.errorObjType,o1:ed.obj1Suffix||'',o2:ed.obj2Suffix||'',id1:ed.obj1,id2:ed.obj2,pos:ed.position,clr:ed.clearance,minD:ed.minDistance}); } } }
const lines=(await eda.pcb_PrimitiveLine.getAll()).map(l=>({id:l.primitiveId,net:l.net,layer:l.layer,sx:l.startX,sy:l.startY,ex:l.endX,ey:l.endY,w:l.lineWidth}));
const vias=(await eda.pcb_PrimitiveVia.getAll()).map(v=>({id:v.primitiveId,net:v.net,x:v.x,y:v.y,d:v.diameter,h:v.holeDiameter}));
return {det,lines,vias};
