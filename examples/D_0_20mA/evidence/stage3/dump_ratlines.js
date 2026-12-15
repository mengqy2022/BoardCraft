const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,2500));
let all=[], pages=0, meta=null;
for(let pg=1;pg<=20;pg++){
  let rl=null;
  try{ rl=await eda.pcb_Document.getRatlines({page:pg,pageSize:200}); }catch(e){ rl=await eda.pcb_Document.getRatlines(); }
  const items=(rl&&rl.items)||[];
  meta=meta||{keys:rl&&Object.keys(rl)};
  if(!items.length) break;
  all=all.concat(items); pages=pg;
  if(meta && meta.total && all.length>=meta.total) break;
  if(items.length<200) break;
}
const byNet={};
for(const r of all){ (byNet[r.net]=byNet[r.net]||[]).push(r); }
const cnt={}; for(const n in byNet) cnt[n]=byNet[n].length;
return {pages, meta, total:all.length, cnt, items:all};
