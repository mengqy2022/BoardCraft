const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,700));
const cs=await eda.pcb_PrimitiveComponent.getAll();
const c0=cs[0];
const pid=c0.getState_PrimitiveId();
const bx=c0.getState_X(), by=c0.getState_Y();
const out={pid, bx, by, des:c0.getState_Designator(), n:cs.length};
// A: 移到板框外上方
try{ await eda.pcb_PrimitiveComponent.modify(pid,{x:300,y:2250}); out.A='ok'; }
catch(e){ out.A=String(e)+' || '+(e&&e.stack?e.stack.split('\n').slice(0,4).join(' ~ '):''); }
// 读回
try{ const c1=await eda.pcb_PrimitiveComponent.get(pid); out.Ax=c1?c1.getState_X():'get=null'; }
catch(e){ out.Aerr=String(e); }
// B: 移回
try{ await eda.pcb_PrimitiveComponent.modify(pid,{x:bx,y:by}); out.B='ok'; }
catch(e){ out.B=String(e); }
try{ const c2=await eda.pcb_PrimitiveComponent.get(pid); out.Bx=c2?c2.getState_X():'get=null'; out.By=c2?c2.getState_Y():''; }
catch(e){ out.Berr=String(e); }
return out;
