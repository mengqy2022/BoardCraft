const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
// 找出所有网络标签属性（Key==='Net Label' 或 value在网名表中）
const all=await eda.sch_PrimitiveAttribute.getAll();
const nets=new Set(["GND","+3V3","+5V","VBUS1","VBUS2","VBAT","A3V3","AGND","VREF+","USB_D+","USB_D-","USB_D+_2","USB_D-_2","UART_TXD","UART_RXD","UD+","UD-","SPI_CS","SPI_MISO","SPI_MOSI","SPI_CLK","OSC_IN","OSC_OUT","OSC32_IN","OSC32_OUT","NRST","BOOT0","LED","BUZZER","EC_A","EC_B","EC_S","TFT_SCL","TFT_SDA","TFT_RES","TFT_DC","TFT_CS","TFT_BLK","PA0","PA1","PA2","PA3","PA4","PA6","EXT_BAT","CC1","CC2"]);
const labels=(all||[]).filter(a=>{ const k=a.getState_Key&&a.getState_Key(); const v=a.getState_Value&&a.getState_Value(); return nets.has(v) && /net/i.test(String(k||'')); });
const spi=labels.filter(a=>a.getState_Value()==='SPI_CS');
// 删除 SPI_CS 全部标签
let del=0; const errs=[];
for(const a of spi){ try{ await eda.sch_PrimitiveAttribute.delete(a.getState_PrimitiveId()); del++; }catch(e){errs.push(String(e).slice(0,40));} }
await new Promise(r=>setTimeout(r,1200));
const txt=await eda.sch_Netlist.getNetlist('Protel2');
const lines=(txt||'').split(/\r?\n/); const i=lines.findIndex(l=>/^SPI_CS\s*$/.test(l));
const drc=await eda.sch_Drc.check(true,false,true);
const onenet=(drc||[]).filter(g=>g.rule==='ONENETNAME').length;
return {labelTotal:labels.length,spiLabels:spi.length,deleted:del,errs,netBlock:lines.slice(i,i+5),onenetAfter:onenet,drcTotal:(drc||[]).length};
