const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const comps=await eda.pcb_PrimitiveComponent.getAll();
const c=comps.find(x=>x.designator==='U1');
const ps=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
const before=ps.map(p=>({pad:String(p.padNumber||p.number),net:p.net,x:p.x,y:p.y,pid:p.primitiveId,keys:Object.keys(p)}));
const log={before};
// 尝试给第一个焊盘改网名
const p0=ps[0];
log.p0={pad:String(p0.padNumber||p0.number),net:p0.net,pid:p0.primitiveId};
try{
  const o=await eda.pcb_PrimitivePad.get(p0.primitiveId);
  log.get={ok:!!o, keys:o?Object.keys(o):null, net:o?o.net:null};
}catch(e){ log.get={err:String(e).slice(0,100)}; }
try{
  const o=await eda.pcb_PrimitivePad.modify(p0.primitiveId,{net:'ZZTESTNET'});
  log.modify={ok:!!o, ret:o?String(o).slice(0,80):null};
}catch(e){ log.modify={err:String(e).slice(0,120)}; }
await new Promise(r=>setTimeout(r,800));
const ps2=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
log.after=ps2.map(p=>({pad:String(p.padNumber||p.number),net:p.net}));
return log;
