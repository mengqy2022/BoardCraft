const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const drc=await eda.pcb_Drc.check(true,false,true);
const lines=(await eda.pcb_PrimitiveLine.getAll()).map(l=>({id:l.primitiveId,net:l.net,layer:l.layer,x1:l.x1,y1:l.y1,x2:l.x2,y2:l.y2,w:l.lineWidth||l.width}));
const comps=await eda.pcb_PrimitiveComponent.getAll();
const pads=[];
for(const c of comps){
  const ps=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  for(const p of (ps||[])) pads.push({des:c.designator,pad:String(p.padNumber||p.number||p.pinNumber),net:p.net,x:p.x,y:p.y});
}
const sel=(n)=>lines.filter(l=>l.net===n);
return {drcCount:drc.length, drc:JSON.stringify(drc),
  n17:sel('$1N17'), n19:sel('$1N19'),
  p3v3:sel('+3V3'), p12v:sel('+12V'),
  pads17:pads.filter(p=>p.net==='$1N17'), pads19:pads.filter(p=>p.net==='$1N19'),
  allNets:[...new Set(lines.map(l=>l.net))].sort(), lines:lines, pads:pads,
  lineCount:lines.length};
