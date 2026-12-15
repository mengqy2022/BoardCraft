const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,900));
const ps=(await eda.pcb_PrimitivePolyline.getAll())||[];
const out=[];
for(const p of ps){
  const o={};
  for(const k in p){ const v=p[k]; if(typeof v==='function') continue; o[k]=v; }
  const fns=[];
  for(const k in p){ if(typeof p[k]==='function') fns.push(k); }
  o._fns=fns;
  // 尝试调用所有 getState_*
  const st={};
  for(const f of fns){ if(f.startsWith('getState_')){ try{ const v=p[f](); st[f.slice(9)]=(v&&typeof v==='object'?JSON.parse(JSON.stringify(v)):v); }catch(e){ st[f.slice(9)]='ERR'; } } }
  o._states=st;
  out.push(o);
}
return {n:ps.length, out};
