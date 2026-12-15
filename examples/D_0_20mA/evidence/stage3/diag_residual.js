// 诊断：清铜后残留的走线到底是什么
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,800));
const out={rounds:[]};
for(let round=1;round<=4;round++){
  const ls=await eda.pcb_PrimitiveLine.getAll()||[];
  let n=0; const errs=[];
  for(const l of ls){ try{ await eda.pcb_PrimitiveLine.delete(l.primitiveId); n++; }catch(e){ errs.push(String(e).slice(0,90)); } }
  await new Promise(r=>setTimeout(r,900));
  const left=await eda.pcb_PrimitiveLine.getAll()||[];
  out.rounds.push({round, deleted:n, left:left.length, errs:errs.slice(0,3)});
  if(left.length===0) break;
  if(round===4){
    out.remaining=left.map(l=>{
      const o={};
      for(const k in l){ if(typeof l[k]!=='function') o[k]=l[k]; }
      return o;
    });
  }
}
// 顺便查其他图元类型
out.pours=(await eda.pcb_PrimitivePour.getAll()||[]).length;
out.poured=(await eda.pcb_PrimitivePoured.getAll()||[]).length;
out.polys=(await eda.pcb_PrimitivePolyline.getAll()||[]).map(p=>({layer:p.layer,lw:p.lineWidth}));
out.vias=(await eda.pcb_PrimitiveVia.getAll()||[]).length;
return out;
