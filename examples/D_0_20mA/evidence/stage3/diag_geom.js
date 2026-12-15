const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const comps=await eda.pcb_PrimitiveComponent.getAll();
const polys=await eda.pcb_PrimitivePolyline.getAll();
const outlinePts=[];
for(const p of (polys||[])){
  if(p.layer!==11) continue;
  const poly=p.getState?p.getState_Polygon():p.polygon;
  const inner=poly&&poly.polygon?poly.polygon:poly;
  let pts=[];
  try{ const d=eda.pcb_MathPolygon.discretize(poly); pts=d&&(d.points||d)?(d.points||d):d; }catch(e){ pts=[]; }
  outlinePts.push({raw:inner, discretized:pts});
}
let minX=1e18,maxX=-1e18,minY=1e18,maxY=-1e18;
for(const c of comps){ minX=Math.min(minX,c.x); maxX=Math.max(maxX,c.x); minY=Math.min(minY,c.y); maxY=Math.max(maxY,c.y); }
const lines=await eda.pcb_PrimitiveLine.getAll();
let lminX=1e18,lmaxX=-1e18,lminY=1e18,lmaxY=-1e18;
for(const l of lines){ lminX=Math.min(lminX,l.startX,l.endX); lmaxX=Math.max(lmaxX,l.startX,l.endX); lminY=Math.min(lminY,l.startY,l.endY); lmaxY=Math.max(lmaxY,l.startY,l.endY); }
return {compBBox:{minX,maxX,minY,maxY}, lineBBox:{minX:lminX,maxX:lmaxX,minY:lminY,maxY:lmaxY}, outlinePts, compCount:comps.length};
