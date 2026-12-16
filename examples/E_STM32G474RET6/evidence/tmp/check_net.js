const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,500));
const txt = await eda.sch_Netlist.getNetlist('Protel2');
// 找出 SPI_CS 行
let lines=(txt||'').split(/\r?\n/);
const spi=lines.filter(l=>/SPI_CS/i.test(l));
return {len:(txt||'').length, spiLines:spi.slice(0,10), head:lines.slice(0,12)};
