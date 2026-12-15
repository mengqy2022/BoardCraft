const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const log=[];
// ---- 1) 删除 U6 簇 w=20 的补线（按坐标精确匹配）----
const DEL=[
 [2017.12,971.93,1997.44,971.93],
 [2036.81,971.93,2056.49,971.93],
 [2036.81,971.93,2017.12,971.93],
 [2017.12,971.93,2017.12,1025.00],
 [2046.65,1025.00,2017.12,1025.00],
 [2017.12,1025.00,2015.00,1025.00]
];
const all=await eda.pcb_PrimitiveLine.getAll();
const victims=[];
for(const d of DEL){
  for(const l of all){
    const m=(a,b)=>Math.abs(a-b)<0.05;
    if(l.net==='+3V3' && l.layer===1 &&
       ((m(l.startX,d[0])&&m(l.startY,d[1])&&m(l.endX,d[2])&&m(l.endY,d[3])) ||
        (m(l.startX,d[2])&&m(l.startY,d[3])&&m(l.endX,d[0])&&m(l.endY,d[1])))){
      victims.push(l);
    }
  }
}
const seen=new Set(); const uniq=[];
for(const v of victims){ if(!seen.has(v.primitiveId)){seen.add(v.primitiveId); uniq.push(v);} }
for(const v of uniq){ try{ await eda.pcb_PrimitiveLine.delete(v.primitiveId); log.push('DEL '+(v.startX)+','+(v.startY)+'->'+(v.endX)+','+(v.endY)); }catch(e){ log.push('DELFAIL '+String(e).slice(0,80)); } }
await new Promise(r=>setTimeout(r,900));
// ---- 2) 以 w=10 重建 U6 簇 ----
const ADD=[
 [2017.12,971.93,1997.44,971.93],
 [2036.81,971.93,2056.49,971.93],
 [2036.81,971.93,2017.12,971.93],
 [2017.12,971.93,2017.12,1025.00],
 [2046.65,1025.00,2017.12,1025.00],
 [2017.12,1025.00,2015.00,1025.00]
];
for(const a of ADD){
  try{ await eda.pcb_PrimitiveLine.create('+3V3',1,a[0],a[1],a[2],a[3],10,false); log.push('ADD +3V3 ('+a[0]+','+a[1]+')->('+a[2]+','+a[3]+') w10'); }
  catch(e){ log.push('ADDFAIL '+String(e).slice(0,90)); }
}
// ---- 3) GND 底层绕行补线 ----
const GS=[[759.40,1590.00,790.00,1590.00,1],[790.00,1590.00,790.00,1795.00,2],[790.00,1795.00,815.00,1795.00,2],[815.00,1795.00,786.70,1795.00,1]];
for(const g of GS){
  try{ await eda.pcb_PrimitiveLine.create('GND',g[4],g[0],g[1],g[2],g[3],10,false); log.push('ADD GND L'+g[4]+' ('+g[0]+','+g[1]+')->('+g[2]+','+g[3]+')'); }
  catch(e){ log.push('GNDFAIL '+String(e).slice(0,90)); }
}
for(const v of [[790.00,1590.00],[815.00,1795.00]]){
  try{ await eda.pcb_PrimitiveVia.create(v[0],v[1],'GND',12,24,false); log.push('ADD via ('+v[0]+','+v[1]+')'); }
  catch(e){ log.push('VIAFAIL '+String(e).slice(0,90)); }
}
await new Promise(r=>setTimeout(r,2000));
try{ await eda.pcb_PrimitivePour.rebuildAllCopperRegions(); }catch(e){ log.push('POUR '+String(e).slice(0,60)); }
await new Promise(r=>setTimeout(r,2000));
const drc=await eda.pcb_Drc.check(true,false,true);
const det=[];
for(const g of drc){ for(const it of (g.list||[])){ for(const e of (it.list||[])){ const ed=(e.explanation||{}).errData||{};
  det.push({g:g.name,t:e.errorObjType,o1:ed.obj1Suffix||(e.obj1&&e.obj1.suffix)||'',o2:ed.obj2Suffix||(e.obj2&&e.obj2.suffix)||'',pos:ed.position}); } } }
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,2500));
const rl=await eda.pcb_Document.getRatlines();
const lines2=await eda.pcb_PrimitiveLine.getAll();
return {log,lines:lines2.length,drcGroups:drc.length,drcItems:det.length,det,rats:(rl&&rl.items||[]).map(r=>({net:r.net,s:[r.start.x,r.start.y],e:[r.end.x,r.end.y],len:r.length}))};
