const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const nl=await eda.pcb_Net.getNetlist();
const names=await eda.pcb_Net.getAllNetsName();
let sample=null;
try{ sample=await eda.pcb_Net.getNet('VBUS'); }catch(e){ sample='ERR '+String(e).slice(0,100); }
return {type:typeof nl, isArray:Array.isArray(nl), len:(nl&&nl.length)||0, head:JSON.stringify(nl).slice(0,2500), names:(names&&names.length), vbus:JSON.stringify(sample).slice(0,2000)};
