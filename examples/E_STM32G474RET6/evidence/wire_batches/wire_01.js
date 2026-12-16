// 连线批次 1 - 短引出线+网络标签
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const T=[["GND", 45.00000000000001, 645, "left"], ["GND", 115, 645, "right"], ["GND", 44.99999999999999, 755, "left"], ["GND", 115, 755, "right"], ["GND", 265, 645, "left"], ["GND", 335, 645, "right"], ["GND", 265, 755, "left"], ["GND", 335, 755, "right"], ["GND", 540, 770, "left"], ["GND", 795, 685, "left"], ["GND", 660, 470, "left"], ["GND", 85, 465, "left"], ["GND", 85, 305, "left"], ["GND", 275, 435, "right"], ["GND", 275, 595, "right"], ["GND", 980, 620, "right"], ["GND", 555, 700, "right"], ["GND", 675, 700, "right"], ["GND", 140, 320, "right"], ["GND", 240, 320, "right"], ["GND", 140, 600, "right"], ["GND", 240, 600, "right"], ["GND", 80, 400, "right"], ["GND", 80, 520, "right"], ["GND", 680, 420, "right"], ["GND", 680, 520, "right"], ["GND", 380, 400, "right"], ["GND", 440, 240, "right"], ["GND", 900, 400, "right"], ["GND", 970, 400, "right"]];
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