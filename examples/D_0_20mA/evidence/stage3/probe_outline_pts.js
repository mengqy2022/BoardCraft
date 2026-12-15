const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,900));
const ps=await eda.pcb_PrimitivePolyline.getAll();
const out=[];
for(const p of ps){
  if(p.layer!==11) continue;
  const polyObj=p.polygon;                 // {polygon:['R',...]}
  const r={raw:polyObj.polygon};
  try{
    const mp=eda.pcb_MathPolygon.createPolygon(polyObj.polygon);
    r.pts=JSON.parse(JSON.stringify(eda.pcb_MathPolygon.discretize(mp)));
  }catch(e){ r.err='disc '+String(e).slice(0,140); }
  try{ r.w=eda.pcb_MathPolygon.calculateWidth(mp); r.h=eda.pcb_MathPolygon.calculateHeight(mp); }catch(e){ r.err2=String(e).slice(0,120); }
  out.push(r);
}
return out;
