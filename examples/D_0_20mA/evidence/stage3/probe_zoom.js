const out={};
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,900));
out.hide11=await eda.pcb_Layer.setLayerInvisible(11);
await new Promise(r=>setTimeout(r,400));
// zoomToRegion 签名探测
const tries=[
  ()=>eda.dmt_EditorControl.zoomToRegion(TAB,{x1:0,y1:0,x2:500,y2:500}),
  ()=>eda.dmt_EditorControl.zoomToRegion(TAB,0,0,500,500),
  ()=>eda.dmt_EditorControl.zoomToRegion(TAB,{minX:0,minY:0,maxX:500,maxY:500}),
  ()=>eda.dmt_EditorControl.zoomToRegion({tabId:TAB,x1:0,y1:0,x2:500,y2:500}),
];
for(let i=0;i<tries.length;i++){
  try{ const r=await tries[i](); out['zr'+i]={ok:true,r:String(r).slice(0,120)}; }
  catch(e){ out['zr'+i]={ok:false,err:String(e).slice(0,150)}; }
}
out.layerStatus=(await eda.pcb_Layer.getAllLayers()).filter(l=>[1,2,11,12].includes(l.id)).map(l=>l.id+':'+l.layerStatus);
return out;
