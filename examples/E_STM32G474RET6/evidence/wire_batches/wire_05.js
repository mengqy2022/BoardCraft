// 连线批次 5 - 短引出线+网络标签
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const T=[["USB_D-", 660, 480, "left"], ["USB_D-", 275, 415, "right"], ["USB_D+_2", 335, 705, "right"], ["USB_D+_2", 335, 695, "right"], ["USB_D-_2", 335, 705, "right"], ["USB_D-_2", 335, 675, "right"], ["UART_TXD", 740, 470, "right"], ["UART_TXD", 275, 405, "right"], ["UART_TXD", 1070, 425, "left"], ["UART_RXD", 740, 480, "right"], ["UART_RXD", 275, 395, "right"], ["UART_RXD", 1130, 425, "right"], ["UD+", 660, 490, "left"], ["UD-", 660, 480, "left"], ["SPI_CS", 795, 715, "left"], ["SPI_CS", 275, 475, "right"], ["SPI_MISO", 795, 705, "left"], ["SPI_MISO", 275, 485, "right"], ["SPI_MOSI", 1005, 685, "right"], ["SPI_MOSI", 275, 505, "right"], ["SPI_CLK", 1005, 695, "right"], ["SPI_CLK", 275, 495, "right"], ["OSC_IN", 40, 170, "left"], ["OSC_IN", 85, 565, "left"], ["OSC_IN", 25, 120, "left"], ["OSC_OUT", 100, 190, "right"], ["OSC_OUT", 85, 555, "left"], ["OSC_OUT", 105, 120, "left"], ["OSC32_IN", 280, 180, "left"], ["OSC32_IN", 85, 585, "left"]];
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