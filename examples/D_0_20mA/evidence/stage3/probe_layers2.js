// 探测：图层详细属性 + 2D 预览 tab
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const out={TAB};
try{
  const ls=await eda.PCB_Layer.getAllLayers();
  out.layers=(Array.isArray(ls)?ls:[]).map(l=>{
    const o={}; for(const k in l){ const v=l[k]; if(typeof v!=='object') o[k]=v; }
    return o;
  });
  out.raw0=Array.isArray(ls)&&ls[0]?JSON.parse(JSON.stringify(ls[0])):null;
  out.count=Array.isArray(ls)?ls.length:'NA';
}catch(e){ out.layersErr=String(e).slice(0,300); }
// 预览 tab
try{ const pv=await eda.dmt_EditorControl.openPcb2DPreview(TAB); out.previewTab=pv; }catch(e){ out.prevErr=String(e).slice(0,200); }
return out;
