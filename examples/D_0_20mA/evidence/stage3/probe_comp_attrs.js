// 探测 PCB 器件完整属性（用于布局过程分批重建/移动）
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,900));
const comps=(await eda.pcb_PrimitiveComponent.getAll())||[];
const out=[];
for(const c of comps){
  const o={};
  for(const k of ['PrimitiveId','Designator','Name','Footprint','Layer','X','Y','Rotation','Value',
                  'SupplierId','SupplierName','ManufacturerPart','ComponentKind','Attribute',
                  'UniqueId','Device','DeviceName','ComponentType','Visible','Lock']){
    try{ const f=c['getState_'+k]; if(typeof f==='function'){ const v=f.call(c); if(v!==undefined&&v!==null) o[k]=(typeof v==='object'?JSON.parse(JSON.stringify(v)):v); } }catch(e){}
  }
  try{ o.allState = JSON.parse(JSON.stringify(c.getState && c.getState() ? c.getState() : null)); }catch(e){}
  out.push(o);
}
return {n:comps.length, sample:out.slice(0,3), keys:Object.keys(out[0]||{})};
