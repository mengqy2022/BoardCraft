const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const all=await eda.pcb_PrimitiveLine.getAll();
const res=all.filter(l=>l.net==='$1N19'||l.net==='$1N17');
const del=[];
for(const l of res){
  try{ await eda.pcb_PrimitiveLine.delete(l.primitiveId); del.push('OK '+l.net+' '+l.primitiveId); }
  catch(e){ del.push('FAIL '+l.net+' '+l.primitiveId+' '+String(e).slice(0,120)); }
}
await new Promise(r=>setTimeout(r,1200));
const after=await eda.pcb_PrimitiveLine.getAll();
const drc=await eda.pcb_Drc.check(true,false,true);
let tot=0; const detail=[];
for(const g of drc){ for(const it of (g.list||[])){ const L=it.list||[]; tot+=L.length;
  for(const e of L){ const ed=(e.explanation||{}).errData||{}; detail.push({grp:g.name,sub:it.name,type:e.errorObjType,layer:e.layer,o1:ed.obj1Suffix||(e.obj1&&e.obj1.suffix),o2:ed.obj2Suffix||(e.obj2&&e.obj2.suffix),net:ed.net,pos:ed.position}); } } }
return {del, linesBefore:all.length, linesAfter:after.length, drcGroups:drc.length, drcDetail:tot, detail};
