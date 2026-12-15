// 彻底清场：多轮删除走线 / 过孔 / 铺铜 / 覆铜（EDA 的删除是延迟生效的，
// 单轮删除后仍会残留若干条，必须循环到 0），板框可保留。
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,800));
const keepOutline=!!(__CLI__.args.keepOutline);
const log={lines:0,vias:0,pours:0,poured:0,polys:0,rounds:[],err:[]};
const count=async()=>({
  lines:(await eda.pcb_PrimitiveLine.getAll()||[]).length,
  vias:(await eda.pcb_PrimitiveVia.getAll()||[]).length,
  pours:(await eda.pcb_PrimitivePour.getAll()||[]).length,
  poured:(await eda.pcb_PrimitivePoured.getAll()||[]).length,
  polys:(await eda.pcb_PrimitivePolyline.getAll()||[]).length,
});
for(let round=1;round<=8;round++){
  const before=await count();
  for(const p of (await eda.pcb_PrimitivePour.getAll())||[]){ try{await eda.pcb_PrimitivePour.delete(p.primitiveId);log.pours++;}catch(e){if(log.err.length<6)log.err.push('pour '+String(e).slice(0,60));} }
  for(const x of (await eda.pcb_PrimitivePoured.getAll())||[]){ try{await eda.pcb_PrimitivePoured.delete(x.primitiveId);log.poured++;}catch(e){} }
  for(const x of (await eda.pcb_PrimitiveLine.getAll())||[]){ try{await eda.pcb_PrimitiveLine.delete(x.primitiveId);log.lines++;}catch(e){if(log.err.length<6)log.err.push('line '+String(e).slice(0,60));} }
  for(const x of (await eda.pcb_PrimitiveVia.getAll())||[]){ try{await eda.pcb_PrimitiveVia.delete(x.primitiveId);log.vias++;}catch(e){if(log.err.length<6)log.err.push('via '+String(e).slice(0,60));} }
  if(!keepOutline){
    for(const x of (await eda.pcb_PrimitivePolyline.getAll())||[]){ try{await eda.pcb_PrimitivePolyline.delete(x.primitiveId);log.polys++;}catch(e){} }
  }
  await new Promise(r=>setTimeout(r,900));
  const after=await count();
  log.rounds.push({round, before, after});
  if(after.lines===0 && after.vias===0 && after.pours===0 && after.poured===0) break;
}
const left=await count();
left.comps=(await eda.pcb_PrimitiveComponent.getAll()||[]).length;
return {deleted:log,left};
