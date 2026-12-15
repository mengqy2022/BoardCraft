const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const lines=(await eda.pcb_PrimitiveLine.getAll()).map(l=>({id:l.primitiveId,net:l.net,layer:l.layer,sx:l.startX,sy:l.startY,ex:l.endX,ey:l.endY,w:l.lineWidth}));
const drc=await eda.pcb_Drc.check(true,false,true);
const det=[];
for(const g of drc){ for(const it of (g.list||[])){ for(const e of (it.list||[])){ const edd=(e.explanation||{}).errData||{};
  det.push({g:g.name,sub:it.name,t:e.errorObjType,o1:edd.obj1Suffix||(e.obj1&&e.obj1.suffix)||'',o2:edd.obj2Suffix||(e.obj2&&e.obj2.suffix)||'',obj1:edd.obj1||'',obj2:edd.obj2||'',pos:edd.position}); } } }
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,2500));
const rl=await eda.pcb_Document.getRatlines();
const rats=(rl&&rl.items)||[];
return {lines,det,rats:rats.map(r=>({net:r.net,s:[r.start.x,r.start.y],e:[r.end.x,r.end.y],len:r.length,si:r.startId.slice(0,8),ei:r.endId.slice(0,8)}))};
