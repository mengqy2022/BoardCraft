// 连线批次 3 - 短引出线+网络标签
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const T=[["+3V3", 100, 600, "left"], ["+3V3", 200, 600, "left"], ["+3V3", 40, 520, "left"], ["+3V3", 640, 420, "left"], ["+3V3", 640, 520, "left"], ["+3V3", 340, 400, "left"], ["+3V3", 860, 400, "left"], ["+3V3", 930, 400, "left"], ["+3V3", 990, 400, "left"], ["+3V3", 800, 325, "left"], ["+3V3", 800, 265, "left"], ["+3V3", 660, 320, "right"], ["+3V3", 700, 320, "left"], ["+3V3", 740, 320, "left"], ["+3V3", 420, 200, "left"], ["+3V3", 730, 550, "right"], ["+3V3", 810, 550, "right"], ["+3V3", 890, 550, "right"], ["+3V3", 1070, 505, "left"], ["+3V3", 1130, 505, "right"], ["+3V3", 1070, 415, "left"], ["+3V3", 1130, 415, "right"], ["+5V", 200, 755, "left"], ["+5V", 420, 755, "left"], ["+5V", 540, 750, "left"], ["+5V", 525, 700, "left"], ["+5V", 645, 700, "left"], ["+5V", 1070, 385, "left"], ["+5V", 1130, 385, "right"], ["VBUS1", 115, 745, "right"]];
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