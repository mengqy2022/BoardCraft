const _pcbs=await eda.dmt_Pcb.getAllPcbsInfo();
const P=_pcbs.find(p=>p.name==='PCB2')||_pcbs[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,800));
const J=o=>JSON.parse(JSON.stringify(o));
const cs=await eda.pcb_PrimitiveComponent.getAll();
const ls=await eda.pcb_PrimitiveLine.getAll();
const vs=await eda.pcb_PrimitiveVia.getAll();
const ps=await eda.pcb_PrimitivePour.getAll();
const pd=await eda.pcb_PrimitivePoured.getAll();
const pl=await eda.pcb_PrimitivePolyline.getAll();
const pads=await eda.pcb_PrimitivePad.getAll();
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,2200));
const rat=await eda.pcb_Document.getRatlines({limit:1000});
const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
return {
  TAB, pcb:J(P),
  counts:{comps:cs.length,lines:ls.length,vias:vs.length,pours:ps.length,poured:pd.length,polylines:pl.length,pads:pads.length},
  ratTotal:rat.total,
  drcGroups:arr.map(g=>({name:g.name,count:(g.list||[]).reduce((a,s)=>a+(s.list||[]).length,0)})),
  sampleComponent:cs.length?J(cs[0]):null,
  sampleLine:ls.length?J(ls[0]):null,
  sampleVia:vs.length?J(vs[0]):null,
  samplePour:ps.length?J(ps[0]):null,
  polylines:pl.map(x=>J(x))
};
