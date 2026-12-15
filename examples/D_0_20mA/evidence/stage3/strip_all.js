// 清场：删除全部走线 / 过孔 / 铺铜 / 覆铜 / 板框（用于录制分步帧，随后完整还原）
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,900));
const keepOutline=!!(__CLI__.args.keepOutline);
const log={lines:0,vias:0,pours:0,poured:0,polys:0,err:[]};
for(const p of (await eda.pcb_PrimitivePour.getAll())||[]){ try{await eda.pcb_PrimitivePour.delete(p.primitiveId);log.pours++;}catch(e){log.err.push('pour '+String(e).slice(0,60));} }
for(const x of (await eda.pcb_PrimitiveLine.getAll())||[]){ try{await eda.pcb_PrimitiveLine.delete(x.primitiveId);log.lines++;}catch(e){log.err.push('line '+String(e).slice(0,60));} }
for(const x of (await eda.pcb_PrimitiveVia.getAll())||[]){ try{await eda.pcb_PrimitiveVia.delete(x.primitiveId);log.vias++;}catch(e){log.err.push('via '+String(e).slice(0,60));} }
for(const x of (await eda.pcb_PrimitivePoured.getAll())||[]){ try{await eda.pcb_PrimitivePoured.delete(x.primitiveId);log.poured++;}catch(e){log.err.push('poured '+String(e).slice(0,60));} }
if(!keepOutline){
  for(const x of (await eda.pcb_PrimitivePolyline.getAll())||[]){ try{await eda.pcb_PrimitivePolyline.delete(x.primitiveId);log.polys++;}catch(e){log.err.push('poly '+String(e).slice(0,60));} }
}
await new Promise(r=>setTimeout(r,1500));
const left={lines:(await eda.pcb_PrimitiveLine.getAll()||[]).length,vias:(await eda.pcb_PrimitiveVia.getAll()||[]).length,
            pours:(await eda.pcb_PrimitivePour.getAll()||[]).length,poured:(await eda.pcb_PrimitivePoured.getAll()||[]).length,
            polys:(await eda.pcb_PrimitivePolyline.getAll()||[]).length,
            comps:(await eda.pcb_PrimitiveComponent.getAll()||[]).length};
return {deleted:log,left};
