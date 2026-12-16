// 连线批次 4 - 短引出线+网络标签
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const T=[["VBUS1", 115, 655, "right"], ["VBUS1", 270, 760, "right"], ["VBUS1", 40.00000000000001, 620, "bottom"], ["VBUS2", 335, 745, "right"], ["VBUS2", 335, 655, "right"], ["VBUS2", 490, 760, "right"], ["VBUS2", 260, 620, "bottom"], ["VBAT", 85, 605, "left"], ["VBAT", 320, 550, "right"], ["VBAT", 340, 400, "left"], ["A3V3", 85, 325, "left"], ["A3V3", 40, 400, "left"], ["A3V3", 480, 200, "left"], ["A3V3", 540, 200, "left"], ["A3V3", 1070, 515, "left"], ["A3V3", 1130, 515, "right"], ["AGND", 85, 345, "left"], ["AGND", 80, 400, "right"], ["AGND", 520, 200, "right"], ["AGND", 620, 200, "right"], ["AGND", 1070, 495, "left"], ["AGND", 1130, 495, "right"], ["VREF+", 85, 335, "left"], ["VREF+", 1130, 515, "right"], ["USB_D+", 115, 705, "right"], ["USB_D+", 115, 695, "right"], ["USB_D+", 660, 490, "left"], ["USB_D+", 275, 425, "right"], ["USB_D-", 115, 705, "right"], ["USB_D-", 115, 675, "right"]];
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