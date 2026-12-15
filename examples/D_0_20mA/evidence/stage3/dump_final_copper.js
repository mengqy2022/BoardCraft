// 导出当前 PCB 铜层完整状态（用于删除-截图-还原）
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,800));
const out={};
const lines=await eda.pcb_PrimitiveLine.getAll();
out.lines=(lines||[]).map(l=>({
  net:l.net, layer:l.layer, x1:l.startX, y1:l.startY, x2:l.endX, y2:l.endY, w:l.lineWidth
}));
const vias=await eda.pcb_PrimitiveVia.getAll();
out.vias=(vias||[]).map(v=>({
  net:v.net, x:v.x, y:v.y, h:v.holeDiameter, d:v.diameter, vt:v.viaType
}));
const pours=await eda.pcb_PrimitivePour.getAll();
out.pours=(pours||[]).map(p=>{
  const o={net:p.net,layer:p.layer,name:p.name,lw:p.lineWidth};
  try{
    const pl=p.polygon||p.points||p.region;
    if(pl&&pl.points) o.points=pl.points;
    else if(pl&&pl.vertices) o.points=pl.vertices;
    else o.rawPoints=JSON.parse(JSON.stringify(pl)).toString?undefined:undefined;
  }catch(e){}
  o._keys=Object.keys(p);
  return o;
});
const polys=await eda.pcb_PrimitivePolyline.getAll();
out.polys=(polys||[]).map(p=>({
  id:p.primitiveId, net:p.net, layer:p.layer, w:p.lineWidth, _keys:Object.keys(p),
  _poly:JSON.parse(JSON.stringify(p.polygon||p.points||null))
}));
out.counts={lines:out.lines.length,vias:out.vias.length,pours:out.pours.length,polys:out.polys.length};
return out;
