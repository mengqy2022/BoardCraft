// 连线批次 2 - 短引出线+网络标签
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const T=[["GND", 1030, 400, "right"], ["GND", 55, 120, "right"], ["GND", 135, 120, "right"], ["GND", 285, 120, "right"], ["GND", 345, 120, "right"], ["GND", 460, 560, "right"], ["GND", 680, 220, "left"], ["GND", 800, 320, "right"], ["GND", 860, 320, "right"], ["GND", 730, 570, "right"], ["GND", 810, 570, "right"], ["GND", 890, 570, "right"], ["GND", 820, 160, "bottom"], ["GND", 660, 220, "right"], ["GND", 800, 335, "left"], ["GND", 950, 500, "right"], ["GND", 850, 500, "left"], ["GND", 850, 490, "left"], ["+3V3", 540, 760, "left"], ["+3V3", 650, 760, "right"], ["+3V3", 1005, 715, "right"], ["+3V3", 85, 455, "left"], ["+3V3", 85, 295, "left"], ["+3V3", 275, 445, "right"], ["+3V3", 275, 605, "right"], ["+3V3", 740, 490, "right"], ["+3V3", 740, 460, "right"], ["+3V3", 940, 620, "left"], ["+3V3", 100, 320, "left"], ["+3V3", 200, 320, "left"]];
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