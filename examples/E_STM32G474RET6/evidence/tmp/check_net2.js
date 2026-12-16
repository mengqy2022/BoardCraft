const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const txt = await eda.sch_Netlist.getNetlist('Protel2');
const lines=(txt||'').split(/\r?\n/);
const i=lines.findIndex(l=>/^SPI_CS\s*$/.test(l));
return {index:i, block:lines.slice(Math.max(0,i-2),i+12), wireCount:(await eda.sch_PrimitiveWire.getAll()||[]).length, labelCount:(await eda.sch_PrimitiveAttribute.getAll()||[]).length};
