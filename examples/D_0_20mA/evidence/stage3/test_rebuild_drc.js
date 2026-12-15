const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,2500));
const log=[];
const ck=async function(tag){
  const d=await eda.pcb_Drc.check(true,false,true);
  let n=0; const gs=[];
  for(const g of (Array.isArray(d)?d:[])){
    gs.push(g.title||g.ruleTitle||g.rule||'?');
    if(Array.isArray(g.list)) for(const it of g.list){ if(Array.isArray(it.list)) n+=it.list.length; }
  }
  log.push({tag:tag, groups:(Array.isArray(d)?d.length:null), items:n, titles:gs});
};
await ck('baseline');
try{ await eda.pcb_PrimitivePour.rebuildAllCopperRegions(); }catch(e){ log.push({rebuildErr:String(e).slice(0,100)}); }
await new Promise(r=>setTimeout(r,1500)); await ck('after rebuild +1.5s');
await new Promise(r=>setTimeout(r,3000)); await ck('after rebuild +4.5s');
await new Promise(r=>setTimeout(r,5000)); await ck('after rebuild +9.5s');
try{ await eda.pcb_PrimitivePour.rebuildAllCopperRegions(); }catch(e){}
await new Promise(r=>setTimeout(r,1500)); await ck('rebuild2 +1.5s');
return log;
