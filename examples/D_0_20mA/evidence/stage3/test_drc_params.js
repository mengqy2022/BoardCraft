const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cnt=b=>{let n=0;for(const g of (b||[])){for(const it of (g.list||[])){n+=(it.list||[]).length;}}return n;};
const combos=[[true,false,true],[true,true,true],[false,true,true],[true,false,false],[false,false,true],[false,true,false],[true,true,false],[false,false,false]];
const res=[];
for(const c of combos){
  let out=null,err=null;
  try{ const b=await eda.pcb_Drc.check(c[0],c[1],c[2]); out={groups:(b||[]).length,items:cnt(b)}; }catch(e){ err=String(e).slice(0,120); }
  res.push({combo:c.join(','),out,err});
}
let det=null;
try{ const d=await eda.pcb_Drc.checkDetailed(true,false,true); det={n:(d&&d.length)||0, head:JSON.stringify(d).slice(0,400)}; }catch(e){ det='ERR '+String(e).slice(0,150); }
return {res,det};
