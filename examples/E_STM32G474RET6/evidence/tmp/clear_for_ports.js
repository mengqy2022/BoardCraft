const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const nets=new Set(["GND","+3V3","+5V","VBUS1","VBUS2","VBAT","A3V3","AGND","VREF+","USB_D+","USB_D-","USB_D+_2","USB_D-_2","UART_TXD","UART_RXD","UD+","UD-","SPI_CS","SPI_MISO","SPI_MOSI","SPI_CLK","OSC_IN","OSC_OUT","OSC32_IN","OSC32_OUT","NRST","BOOT0","LED","BUZZER","EC_A","EC_B","EC_S","TFT_SCL","TFT_SDA","TFT_RES","TFT_DC","TFT_CS","TFT_BLK","PA0","PA1","PA2","PA3","PA4","PA6","EXT_BAT","CC1","CC2"]);
const all=await eda.sch_PrimitiveAttribute.getAll();
let dl=0;
for(const a of (all||[])){ const v=a.getState_Value&&a.getState_Value(); if(v&&nets.has(v)){ try{await eda.sch_PrimitiveAttribute.delete(a.getState_PrimitiveId());dl++;}catch(e){} } }
const wires=await eda.sch_PrimitiveWire.getAll();
let wc=0;
for(const w of (wires||[])){ const n=w.getState_Net&&w.getState_Net(); if(n&&nets.has(n)){ try{w.setState_Net('');await w.done();wc++;}catch(e){} } }
await new Promise(r=>setTimeout(r,800));
return {labelsDeleted:dl,wiresCleared:wc};
