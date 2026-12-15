const cnt=b=>{let n=0;const arr=Array.isArray(b)?b:[];for(const g of arr){const its=g&&g.list;if(!Array.isArray(its))continue;for(const it of its){const l=it&&it.list;n+=(Array.isArray(l)?l.length:0);}}return n;};
// ===== PCB =====
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
// ===== 先重建连接树（startCalculatingRatline），再做 DRC =====
// 否则同一脚本内刚还原过的铜层会因连接树陈旧而误报 Connection Error
await new Promise(r=>setTimeout(r,2000));
try{ await eda.pcb_Document.startCalculatingRatline(); }catch(e){}
await new Promise(r=>setTimeout(r,3000));
try{ await eda.pcb_PrimitivePour.rebuildAllCopperRegions(); }catch(e){}
await new Promise(r=>setTimeout(r,3000));
let drcFull=await eda.pcb_Drc.check(true,false,true);
if(Array.isArray(drcFull)&&drcFull.length){
  // 复核：等待连接树/铺铜区域稳定后重查一次
  await new Promise(r=>setTimeout(r,3000));
  try{ await eda.pcb_Document.startCalculatingRatline(); }catch(e){}
  await new Promise(r=>setTimeout(r,2000));
  const drcFull2=await eda.pcb_Drc.check(true,false,true);
  if(Array.isArray(drcFull2)&&drcFull2.length<drcFull.length) drcFull=drcFull2;
}
const drcNoConn=await eda.pcb_Drc.check(false,false,false);
const comps=await eda.pcb_PrimitiveComponent.getAll();
const pads=[];
for(const c of comps){ const ps=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  for(const p of (ps||[])) pads.push({des:c.designator,pad:String(p.padNumber||p.number||p.pinNumber),net:p.net}); }
const lines=(await eda.pcb_PrimitiveLine.getAll()).map(l=>({net:l.net,layer:l.layer,w:l.lineWidth,sx:l.startX,sy:l.startY,ex:l.endX,ey:l.endY}));
const vias=(await eda.pcb_PrimitiveVia.getAll()).map(v=>({net:v.net,x:v.x,y:v.y,d:v.diameter,h:v.holeDiameter}));
const pours=(await eda.pcb_PrimitivePour.getAll()).map(p=>({net:p.net,layer:p.layer,name:p.name}));
const poured=(await eda.pcb_PrimitivePoured.getAll()).length;
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,2500));
const rl=await eda.pcb_Document.getRatlines();
const pcbNetlist=await eda.pcb_Net.getNetlist();
// 保存文档
let saveMsg='';
try{ await eda.pcb_Document.save(); saveMsg='saved'; }catch(e){ saveMsg='ERR '+String(e).slice(0,120); }
const out={
 pcb:{drcFullGroups:Array.isArray(drcFull)?drcFull.length:0,drcFullItems:cnt(drcFull),
      drcNoConnGroups:Array.isArray(drcNoConn)?drcNoConn.length:0,drcNoConnItems:cnt(drcNoConn),
      ratlines:(rl&&rl.items&&rl.items.length)||0,
      components:comps.length,pads:pads.length,padsWithNet:pads.filter(p=>p.net).length,
      distinctNets:[...new Set(pads.map(p=>p.net).filter(Boolean))].length,
      lines:lines.length,vias:vias.length,pours:pours.length,poured,
      linesByLayer:{L1:lines.filter(l=>l.layer===1).length,L2:lines.filter(l=>l.layer===2).length},
      saveMsg, netlistLen:(pcbNetlist&&pcbNetlist.length)||0}};
return out;
