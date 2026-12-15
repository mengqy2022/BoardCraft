const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,900));
const out={};
const b=await eda.dmt_EditorControl.zoomToAllPrimitives(TAB);
out.zoomAll=JSON.parse(JSON.stringify(b));
// 当前状态下所有图元包围盒（手工：器件+走线+过孔+板框）
const comps=await eda.pcb_PrimitiveComponent.getAll();
const xs=[],ys=[];
for(const c of comps){ const x=c.getState_X(),y=c.getState_Y(); xs.push(x);ys.push(y); }
out.compBBox={x1:Math.min(...xs),x2:Math.max(...xs),y1:Math.min(...ys),y2:Math.max(...ys)};
// 板框 polygon
const ps=await eda.pcb_PrimitivePolyline.getAll();
out.polys=ps.map(p=>({layer:p.layer,poly:p.polygon&&p.polygon.polygon}));
// 试 mathPolygon 取点
try{
  const mp=eda.pcb_MathPolygon;
  out.mpMethods=Object.getOwnPropertyNames(mp).filter(k=>typeof mp[k]==='function');
}catch(e){ out.mpMethods='ERR '+String(e).slice(0,100); }
return out;
