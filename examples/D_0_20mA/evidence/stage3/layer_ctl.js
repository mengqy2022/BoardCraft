// 图层可见性控制（不删改任何图元）
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,900));
const visible=__CLI__.args.visible||[];
const invisible=__CLI__.args.invisible||[];
const res=[];
for(const id of invisible){ try{ res.push(['HIDE',id,await eda.pcb_Layer.setLayerInvisible(id)]); }catch(e){ res.push(['HIDE',id,'ERR '+String(e).slice(0,120)]); } }
for(const id of visible){ try{ res.push(['SHOW',id,await eda.pcb_Layer.setLayerVisible(id)]); }catch(e){ res.push(['SHOW',id,'ERR '+String(e).slice(0,120)]); } }
await new Promise(r=>setTimeout(r,700));
// 复查
const ls=await eda.pcb_Layer.getAllLayers();
const watch=[1,2,3,9,11,12];
const status={};
for(const l of (ls||[])){ if(watch.includes(l.id)) status[l.id]=l.name+'|status='+l.layerStatus; }
return {res,status};
