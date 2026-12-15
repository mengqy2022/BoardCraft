// 导出全部 PCB 器件属性 + 板框实际坐标范围（用于布局/布线过程分步录制）
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,900));

const comps=(await eda.pcb_PrimitiveComponent.getAll())||[];
const out=[];
for(const c of comps){
  const o={};
  for(const k of ['PrimitiveId','Designator','Layer','X','Y','Rotation','SupplierId']){
    try{ const f=c['getState_'+k]; if(typeof f==='function'){ const v=f.call(c); if(v!==undefined&&v!==null) o[k]=v; } }catch(e){}
  }
  try{ const fp=c.getState_Footprint(); if(fp) o.Footprint={name:fp.name,uuid:fp.uuid,libraryUuid:fp.libraryUuid}; }catch(e){}
  out.push(o);
}

// 板框 polyline 的点坐标
const polys=[];
for(const p of (await eda.pcb_PrimitivePolyline.getAll())||[]){
  const o={};
  for(const k of ['PrimitiveId','Layer','LineWidth','Net']){
    try{ const f=p['getState_'+k]; if(typeof f==='function'){ const v=f.call(c===undefined?p:p); if(v!==undefined&&v!==null) o[k]=v; } }catch(e){}
  }
  try{ const pts=p.getState_Points ? p.getState_Points() : (p.getState_PointList?p.getState_PointList():null); if(pts) o.Points=JSON.parse(JSON.stringify(pts)); }catch(e){}
  try{ o.raw=JSON.parse(JSON.stringify(p.getState?p.getState():null)); }catch(e){}
  polys.push(o);
}

const xs=out.map(c=>c.X), ys=out.map(c=>c.Y);
return {
  comps:out,
  polys,
  compBBox:{x1:Math.min(...xs),x2:Math.max(...xs),y1:Math.min(...ys),y2:Math.max(...ys)},
  layers:[...new Set(out.map(c=>c.Layer))],
  counts:{n:out.length}
};
