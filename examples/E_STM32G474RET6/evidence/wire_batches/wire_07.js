// 连线批次 7 - 短引出线+网络标签
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const T=[["TFT_SDA", 800, 305, "left"], ["TFT_RES", 85, 505, "left"], ["TFT_RES", 800, 295, "left"], ["TFT_DC", 85, 515, "left"], ["TFT_DC", 800, 285, "left"], ["TFT_CS", 85, 525, "left"], ["TFT_CS", 800, 275, "left"], ["TFT_BLK", 85, 535, "left"], ["TFT_BLK", 800, 265, "left"], ["PA0", 85, 495, "left"], ["PA0", 750, 570, "left"], ["PA0", 1070, 575, "left"], ["PA1", 85, 485, "left"], ["PA1", 1070, 565, "left"], ["PA2", 85, 475, "left"], ["PA2", 1070, 555, "left"], ["PA3", 85, 445, "left"], ["PA3", 1070, 545, "left"], ["PA4", 85, 435, "left"], ["PA4", 1130, 545, "right"], ["PA6", 85, 415, "left"], ["PA6", 1070, 535, "left"], ["EXT_BAT", 320, 570, "right"], ["EXT_BAT", 1130, 575, "right"], ["CC1", 115, 675, "right"], ["CC1", 39.99999999999999, 660, "top"], ["CC2", 335, 675, "right"], ["CC2", 260, 660, "top"]];
let ok=0;const errs=[];
for(const [net,x,y,side] of T){
  try{
    const ex = side==='left' ? x-25 : x+25;
    await eda.sch_PrimitiveWire.create([[x,y,ex,y]],net);
    await eda.sch_PrimitiveAttribute.createNetLabel(ex,y,net);
    ok++;
  }catch(e){ errs.push(net+'@'+x+','+y+':'+String(e).slice(0,50)); }
}
await new Promise(r=>setTimeout(r,600));
return {requested:T.length,ok,errs};