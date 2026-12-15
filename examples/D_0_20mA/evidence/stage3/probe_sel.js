const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,800));
const out={};
try{ out.sel11=await eda.pcb_Layer.selectLayer(11); }catch(e){ out.sel11='ERR '+String(e).slice(0,150); }
try{ const c=await eda.pcb_Layer.getCurrentLayer(); out.cur=JSON.parse(JSON.stringify(c)); }catch(e){ out.cur='ERR '+String(e).slice(0,150); }
try{ out.vis11=await eda.pcb_Layer.setLayerVisible(11); }catch(e){ out.vis11='ERR '+String(e).slice(0,120); }
return out;
