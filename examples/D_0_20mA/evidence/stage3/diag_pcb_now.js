const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const drc=await eda.pcb_Drc.check(true,false,true);
const comps=await eda.pcb_PrimitiveComponent.getAll();
const pads=[];
for(const c of comps){
  const ps=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  for(const p of (ps||[])) pads.push({des:c.designator,pad:String(p.padNumber||p.number||p.pinNumber),net:p.net,x:p.x,y:p.y,layer:p.layer,pid:p.primitiveId});
}
const lines=(await eda.pcb_PrimitiveLine.getAll()).map(l=>({net:l.net,layer:l.layer,x1:l.x1,y1:l.y1,x2:l.x2,y2:l.y2,w:l.lineWidth||l.width}));
const vias=(await eda.pcb_PrimitiveVia.getAll()).map(v=>({net:v.net,x:v.x,y:v.y,hole:v.hole,d:v.diameter}));
const pours=(await eda.pcb_PrimitivePour.getAll()).map(p=>({net:p.net,layer:p.layer,name:p.name}));
const rules={};
for(const d of drc) rules[d.rule]=(rules[d.rule]||0)+1;
const sample=drc.slice(0,6).map(d=>JSON.stringify(d).slice(0,400));
return {drcCount:drc.length, rules, sample, pads, lines, vias, pours,
  stats:{comps:comps.length,pads:pads.length,lines:lines.length,vias:vias.length,pours:pours.length,
    padsWithNet:pads.filter(p=>p.net).length, distinctPadNets:[...new Set(pads.map(p=>p.net))].length}};
