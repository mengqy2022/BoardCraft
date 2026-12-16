// 器件暂存/回位：args.moves=[{pid,x,y,lock}]，移动前解锁、结束后按需锁回
const _pcbs=await eda.dmt_Pcb.getAllPcbsInfo();
const P=_pcbs.find(p=>p.name==='PCB2')||_pcbs[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,700));
const moves=(__CLI__.args&&__CLI__.args.moves)||[];
const ok=[],fail=[];
for(const m of moves){
  try{
    await eda.pcb_PrimitiveComponent.modify(m.pid,{primitiveLock:false});
    await eda.pcb_PrimitiveComponent.modify(m.pid,{x:m.x,y:m.y});
    if(m.lock) await eda.pcb_PrimitiveComponent.modify(m.pid,{primitiveLock:true});
    ok.push(m.pid);
  }catch(e){fail.push({pid:m.pid,err:String(e).slice(0,140)});}
}
await new Promise(r=>setTimeout(r,900));
return {ok:ok.length,fail,failN:fail.length};
