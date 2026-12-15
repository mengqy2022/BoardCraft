const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const all=await eda.pcb_PrimitiveLine.getAll();
const res=all.filter(l=>l.net==='$1N19'||l.net==='$1N17');
// 同时尝试取其它原语类型
let others={};
for(const t of ['pcb_PrimitiveTrack','pcb_PrimitiveArc','pcb_PrimitivePolyline','pcb_PrimitiveText','pcb_PrimitiveRegion']){
  try{ const a=await eda[t].getAll(); others[t]=a.length; }catch(e){ others[t]='NA:'+String(e).slice(0,40); }
}
return {res:res.map(l=>({id:l.primitiveId,type:l.primitiveType,net:l.net,sx:l.startX,sy:l.startY,ex:l.endX,ey:l.endY,layer:l.layer,w:l.lineWidth})), others, allNets:[...new Set(all.map(l=>l.net))].length};
