const all=await eda.sch_PrimitiveAttribute.getAll();
// 网络标签：type=Attribute 且 key=Name 且 value 在网络表中
const nets=["GND","+3V3","+5V","VBUS1","VBUS2","VBAT","A3V3","AGND","VREF+","USB_D+","USB_D-","USB_D+_2","USB_D-_2","UART_TXD","UART_RXD","UD+","UD-","SPI_CS","SPI_MISO","SPI_MOSI","SPI_CLK","OSC_IN","OSC_OUT","OSC32_IN","OSC32_OUT","NRST","BOOT0","LED","BUZZER","EC_A","EC_B","EC_S","TFT_SCL","TFT_SDA","TFT_RES","TFT_DC","TFT_CS","TFT_BLK","PA0","PA1","PA2","PA3","PA4","PA6","EXT_BAT","CC1","CC2"];
const S=new Set(nets);
const labels=(all||[]).filter(a=>{ const k=a.getState_Key&&a.getState_Key(); const v=a.getState_Value&&a.getState_Value(); return k==='Name' && S.has(v); });
let del=0,errs=[];
for(const a of labels){ try{ await eda.sch_PrimitiveAttribute.delete(a.getState_PrimitiveId()); del++; }catch(e){errs.push(String(e).slice(0,40));} }
await new Promise(r=>setTimeout(r,1500));
const drc=await eda.sch_Drc.check(true,false,true);
const byRule={}; for(const g of (drc||[])) byRule[g.rule]=(byRule[g.rule]||0)+1;
const txt=await eda.sch_Netlist.getNetlist('Protel2');
const lines=(txt||'').split(/\r?\n/); const i=lines.findIndex(l=>/^SPI_CS\s*$/.test(l));
return {labelsFound:labels.length,deleted:del,errs:errs.slice(0,5),drcTotal:(drc||[]).length,byRule,spiBlock:lines.slice(i,i+4),netlistLen:(txt||'').length};
