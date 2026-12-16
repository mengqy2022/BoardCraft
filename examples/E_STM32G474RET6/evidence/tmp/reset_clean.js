const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
let dw=0,dl=0;
for(const w of (await eda.sch_PrimitiveWire.getAll()||[])){ try{await eda.sch_PrimitiveWire.delete(w.getState_PrimitiveId());dw++;}catch(e){} }
const nets=new Set(["GND","+3V3","+5V","VBUS1","VBUS2","VBAT","A3V3","AGND","VREF+","USB_D+","USB_D-","UART_TXD","UART_RXD","SPI_CS","SPI_MISO","SPI_MOSI","SPI_CLK","OSC_IN","OSC_OUT","OSC32_IN","OSC32_OUT","NRST","BOOT0","LED","BUZZER","EC_A","EC_B","EC_S","TFT_SCL","TFT_SDA","TFT_RES","TFT_DC","TFT_CS","TFT_BLK","PA0","PA1","PA2","PA3","PA4","PA6","EXT_BAT","CC1","CC2"]);
for(const a of (await eda.sch_PrimitiveAttribute.getAll()||[])){ const v=a.getState_Value&&a.getState_Value(); if(v&&nets.has(v)){ try{await eda.sch_PrimitiveAttribute.delete(a.getState_PrimitiveId());dl++;}catch(e){} } }
await new Promise(r=>setTimeout(r,800));
// 单点测试：U4.1(795,715) 和 U5.51(275,475) 直接贴标签 SPI_CS
await eda.sch_PrimitiveAttribute.createNetLabel(795,715,'SPI_CS');
await eda.sch_PrimitiveAttribute.createNetLabel(275,475,'SPI_CS');
await new Promise(r=>setTimeout(r,1000));
const txt=await eda.sch_Netlist.getNetlist('Protel2');
const lines=(txt||'').split(/\r?\n/);const i=lines.findIndex(l=>/^SPI_CS\s*$/.test(l));
const drc=await eda.sch_Drc.check(true,false,true);
const byRule={};for(const g of (drc||[]))byRule[g.rule]=(byRule[g.rule]||0)+1;
return {wiresDeleted:dw,labelsDeleted:dl,spiBlock:lines.slice(i,i+5),byRule};
