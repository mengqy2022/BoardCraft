const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cnt=b=>{let n=0;for(const g of (b||[])){for(const it of (g.list||[])){n+=(it.list||[]).length;}}return n;};
const before=await eda.pcb_Drc.check(true,false,true);
const linesBefore=(await eda.pcb_PrimitiveLine.getAll()).length;
const viasBefore=(await eda.pcb_PrimitiveVia.getAll()).length;
// 飞线
let rat=null, ratErr=null;
try{ await eda.pcb_Document.startCalculatingRatline(); await new Promise(r=>setTimeout(r,2000));
     const st=await eda.pcb_Document.getCalculatingRatlineStatus(); rat={status:st};
     const rl=await eda.pcb_Document.getRatlines(); rat.n=(rl&&(rl.length||rl.ratlines&&rl.ratlines.length))||0; rat.head=JSON.stringify(rl).slice(0,1200);
}catch(e){ ratErr=String(e).slice(0,250); }
// 导入变更
let imp=null, impErr=null;
try{ imp=await eda.pcb_Document.importChanges(); }catch(e){ impErr=String(e).slice(0,300); }
await new Promise(r=>setTimeout(r,2500));
const after=await eda.pcb_Drc.check(true,false,true);
const linesAfter=(await eda.pcb_PrimitiveLine.getAll()).length;
const viasAfter=(await eda.pcb_PrimitiveVia.getAll()).length;
return {ratErr,rat,impErr,imp,before:{g:before.length,i:cnt(before)},after:{g:after.length,i:cnt(after)},linesBefore,linesAfter,viasBefore,viasAfter,
  afterDetail:JSON.stringify(after).slice(0,900)};
