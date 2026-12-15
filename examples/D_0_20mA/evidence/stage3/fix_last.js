const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const log=[];
const M=(a,b)=>Math.abs(a-b)<0.05;
// 1) 删除旧过孔 (790,1590)
for(const v of (await eda.pcb_PrimitiveVia.getAll())){
  if(v.net==='GND' && M(v.x,790) && M(v.y,1590)){ try{ await eda.pcb_PrimitiveVia.delete(v.primitiveId); log.push('DEL via (790,1590)'); }catch(e){ log.push('DELVFAIL '+String(e).slice(0,80)); } }
}
// 2) 删除相关 GND 走线
for(const l of (await eda.pcb_PrimitiveLine.getAll())){
  if(l.net!=='GND') continue;
  const hit=(M(l.startX,759.4)&&M(l.startY,1590)&&M(l.endX,790)&&M(l.endY,1590)) ||
            (M(l.startX,790)&&M(l.startY,1590)&&M(l.endX,790)&&M(l.endY,1795));
  if(hit){ try{ await eda.pcb_PrimitiveLine.delete(l.primitiveId); log.push('DEL line ('+l.startX+','+l.startY+')->('+l.endX+','+l.endY+')'); }catch(e){ log.push('DELLFAIL '+String(e).slice(0,80)); } }
}
await new Promise(r=>setTimeout(r,900));
// 3) 重建：V1 移到 (729,1590)
try{ await eda.pcb_PrimitiveLine.create('GND',1,759.40,1590.00,729.00,1590.00,10,false); log.push('ADD GND L1 (759.4,1590)->(729,1590)'); }catch(e){ log.push('A1F '+String(e).slice(0,90)); }
try{ await eda.pcb_PrimitiveLine.create('GND',2,729.00,1590.00,729.00,1795.00,10,false); log.push('ADD GND L2 (729,1590)->(729,1795)'); }catch(e){ log.push('A2F '+String(e).slice(0,90)); }
try{ await eda.pcb_PrimitiveVia.create('GND',729.00,1590.00,12,24,0,null,null,false); log.push('ADD via (729,1590)'); }catch(e){ log.push('A3F '+String(e).slice(0,90)); }
await new Promise(r=>setTimeout(r,2000));
try{ await eda.pcb_PrimitivePour.rebuildAllCopperRegions(); }catch(e){}
await new Promise(r=>setTimeout(r,2000));
const drc=await eda.pcb_Drc.check(true,false,true);
const det=[];
for(const g of drc){ for(const it of (g.list||[])){ for(const e of (it.list||[])){ const ed=(e.explanation||{}).errData||{};
  det.push({g:g.name,t:e.errorObjType,o1:ed.obj1Suffix||'',o2:ed.obj2Suffix||'',pos:ed.position}); } } }
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,2500));
const rl=await eda.pcb_Document.getRatlines();
const lines2=await eda.pcb_PrimitiveLine.getAll();
const vias2=await eda.pcb_PrimitiveVia.getAll();
return {log,lines:lines2.length,vias:vias2.length,drcGroups:drc.length,drcItems:det.length,det,
  rats:(rl&&rl.items||[]).map(r=>({net:r.net,s:[r.start.x,r.start.y],e:[r.end.x,r.end.y]}))};
