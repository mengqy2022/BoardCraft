// 连线批次 6 - 短引出线+网络标签
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const T=[["OSC32_IN", 255, 120, "left"], ["OSC32_OUT", 320, 180, "right"], ["OSC32_OUT", 85, 575, "left"], ["OSC32_OUT", 315, 120, "left"], ["NRST", 85, 545, "left"], ["NRST", 830, 570, "left"], ["NRST", 400, 240, "left"], ["NRST", 520, 560, "right"], ["BOOT0", 275, 565, "right"], ["BOOT0", 460, 200, "right"], ["BOOT0", 420, 560, "left"], ["LED", 275, 385, "right"], ["LED", 780, 320, "right"], ["LED", 760, 320, "left"], ["BUZZER", 275, 545, "right"], ["BUZZER", 800, 180, "left"], ["BUZZER", 780, 220, "right"], ["BUZZER", 720, 220, "right"], ["EC_A", 275, 555, "right"], ["EC_A", 950, 480, "right"], ["EC_A", 860, 400, "left"], ["EC_B", 275, 535, "right"], ["EC_B", 950, 490, "right"], ["EC_B", 930, 400, "left"], ["EC_S", 275, 575, "right"], ["EC_S", 850, 480, "left"], ["EC_S", 990, 400, "left"], ["TFT_SCL", 85, 425, "left"], ["TFT_SCL", 800, 315, "left"], ["TFT_SDA", 85, 415, "left"]];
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