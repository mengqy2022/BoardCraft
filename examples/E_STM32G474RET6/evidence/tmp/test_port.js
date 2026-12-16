const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
// 删 SPI_CS 标签
const all=await eda.sch_PrimitiveAttribute.getAll();
let d=0;
for(const a of (all||[])){ if(a.getState_Value&&a.getState_Value()==='SPI_CS'){ try{await eda.sch_PrimitiveAttribute.delete(a.getState_PrimitiveId());d++;}catch(e){} } }
// 把 SPI_CS 导线的网名改为空匿名
const wires=await eda.sch_PrimitiveWire.getAll();
let wc=0;
for(const w of (wires||[])){ if(w.getState_Net&&w.getState_Net()==='SPI_CS'){ try{ w.setState_Net('');await w.done();wc++; }catch(e){} } }
// 在两个引脚端放 BI 端口
let pc=0;
for(const [x,y] of [[825,715],[305,475]]){ try{ const p=await eda.sch_PrimitiveComponent.createNetPort('BI','SPI_CS',x,y,0,false); if(p)pc++; }catch(e){} }
await new Promise(r=>setTimeout(r,1200));
const drc=await eda.sch_Drc.check(true,false,true);
const byRule={};for(const g of (drc||[]))byRule[g.rule]=(byRule[g.rule]||0)+1;
const txt=await eda.sch_Netlist.getNetlist('Protel2');
const lines=(txt||'').split(/\r?\n/);const i=lines.findIndex(l=>/^SPI_CS\s*$/.test(l));
return {deleted:d,wireCleared:wc,ports:pc,byRule,spiBlock:lines.slice(i,i+5)};
