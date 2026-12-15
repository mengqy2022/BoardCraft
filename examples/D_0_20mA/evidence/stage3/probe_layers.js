// 探测：当前 PCB tab、图层清单、图层可见性 API
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const out={pcb:{uuid:P.uuid,name:P.name}, TAB:TAB};
try{
  const ls=await eda.pcb_Layer.getAll();
  out.layers = Array.isArray(ls)? ls.map(l=>({id:l.id,name:l.name,layerType:l.layerType,type:l.type,visible:l.visible})) : String(ls).slice(0,200);
}catch(e){ out.layersErr=String(e).slice(0,200); }
for(const fn of ['setLayerVisible','setLayerInvisible','getAll','getLayerVisible','setVisible','setInvisible']){
  try{ out['fn_'+fn]= typeof eda.pcb_Layer[fn]; }catch(e){ out['fn_'+fn]='NA'; }
}
// 当前可见状态
try{
  const vis=[];
  for(const l of (Array.isArray(out.layers)?out.layers:[])){ vis.push(l.id); }
  out.ids=vis;
}catch(e){}
// 板框在哪层
try{
  const poly=await eda.pcb_PrimitivePolyline.getAll();
  out.polys=(poly||[]).map(p=>({id:p.primitiveId,layer:p.layer,net:p.net,w:p.lineWidth,n:(p.points&&p.points.length)}));
}catch(e){ out.polyErr=String(e).slice(0,200); }
// 走线分布层
try{
  const lines=await eda.pcb_PrimitiveLine.getAll();
  const byL={}; for(const l of (lines||[])){ byL[l.layer]=(byL[l.layer]||0)+1; }
  out.linesByLayer=byL; out.lineCount=(lines||[]).length;
}catch(e){ out.lineErr=String(e).slice(0,200); }
try{ const vias=await eda.pcb_PrimitiveVia.getAll(); out.viaCount=(vias||[]).length; }catch(e){}
try{ const pours=await eda.pcb_PrimitivePour.getAll(); out.pours=(pours||[]).map(p=>({id:p.primitiveId,layer:p.layer,net:p.net})); }catch(e){}
return out;
