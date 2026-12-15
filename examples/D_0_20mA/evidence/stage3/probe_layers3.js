const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,1500));
const out={};
try{
  const ls=await eda.pcb_Layer.getAllLayers();
  out.isArr=Array.isArray(ls); out.n=Array.isArray(ls)?ls.length:null;
  out.sample=Array.isArray(ls)&&ls[0]?JSON.parse(JSON.stringify(ls[0])):null;
  out.list=(Array.isArray(ls)?ls:[]).map(l=>{
    const o={};
    for(const k in l){ const v=l[k]; o[k]= (v&&typeof v==='object')? (Array.isArray(v)?('[arr '+v.length+']'):('[obj]')) : v; }
    return o;
  });
}catch(e){ out.err=String(e).slice(0,300); }
return out;
