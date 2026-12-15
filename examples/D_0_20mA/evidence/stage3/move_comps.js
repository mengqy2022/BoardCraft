// 器件暂存/回位工具：args.moves = [{pid, x, y}]（仅改坐标，不改旋转/属性）
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,700));
const moves=(__CLI__.args && __CLI__.args.moves) || [];
const ok=[], fail=[];
for(const m of moves){
  try{
    await eda.pcb_PrimitiveComponent.modify(m.pid, {x:m.x, y:m.y});
    const c=await eda.pcb_PrimitiveComponent.get(m.pid);
    ok.push({pid:m.pid, des:c.getState_Designator(), x:c.getState_X(), y:c.getState_Y(),
             rot:c.getState_Rotation(), layer:c.getState_Layer()});
  }catch(e){ fail.push({pid:m.pid, err:String(e).slice(0,120)}); }
}
await new Promise(r=>setTimeout(r,900));
return {ok:ok.length, fail:fail, moved:ok};
