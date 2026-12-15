// 删除重复板框（只保留一个），并输出完整 DRC 详情
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,900));
const polys=await eda.pcb_PrimitivePolyline.getAll();
const del=[];
for(let i=1;i<(polys||[]).length;i++){ try{ await eda.pcb_PrimitivePolyline.delete(polys[i].primitiveId); del.push(polys[i].primitiveId); }catch(e){} }
await new Promise(r=>setTimeout(r,1200));
const drc=await eda.pcb_Drc.check(true,false,true);
const groups=[];
for(const g of (Array.isArray(drc)?drc:[])){
  const items=(g.explanation&&g.explanation.errData)||g.errData||[];
  groups.push({title:g.title||g.ruleTitle||g.rule||'?', n:items.length,
               sample:items.slice(0,2).map(e=>({type:e.type,msg:(e.message||e.explanation||'').toString().slice(0,120),pos:e.pos||e.position||null}))});
}
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,2500));
const rl=await eda.pcb_Document.getRatlines();
let saveMsg=''; try{ await eda.pcb_Document.save(); saveMsg='saved'; }catch(e){ saveMsg='ERR '+String(e).slice(0,100); }
return {deletedPolys:del, polysNow:(await eda.pcb_PrimitivePolyline.getAll()||[]).length,
        drcGroups:groups.length, groups, ratlines:(rl&&rl.items&&rl.items.length)||0,
        lines:(await eda.pcb_PrimitiveLine.getAll()||[]).length,
        vias:(await eda.pcb_PrimitiveVia.getAll()||[]).length,
        pours:(await eda.pcb_PrimitivePour.getAll()||[]).length,
        poured:(await eda.pcb_PrimitivePoured.getAll()||[]).length, saveMsg};
