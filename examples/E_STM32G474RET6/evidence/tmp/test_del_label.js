const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const all=await eda.sch_PrimitiveAttribute.getAll();
const labels=(all||[]).filter(a=>a.getState_Value && /^SPI_CS$/.test(a.getState_Value()));
const info=labels.map(a=>({pid:a.getState_PrimitiveId(),x:a.getState_X(),y:a.getState_Y()}));
// 删掉第二个标签（保留导线与其他标签）
let deleted=0;
if(info.length>1){ try{ await eda.sch_PrimitiveAttribute.delete(info[1].pid); deleted=1;}catch(e){} }
await new Promise(r=>setTimeout(r,1000));
const txt=await eda.sch_Netlist.getNetlist('Protel2');
const lines=(txt||'').split(/\r?\n/);
const i=lines.findIndex(l=>/^SPI_CS\s*$/.test(l));
return {labelCount:info.length,info,deleted,netBlock:lines.slice(i,i+5)};
