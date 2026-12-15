const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const tries=[
 ()=>eda.sch_PrimitiveRectangle.create(10,10,100,60),
 ()=>eda.sch_PrimitiveRectangle.create([10,10,100,60]),
 ()=>eda.sch_PrimitiveRectangle.create(10,10,100,60,'#FF0000'),
 ()=>eda.sch_PrimitiveRectangle.create('RECT',10,10,100,60),
];
const out=[];
for(const t of tries){ try{ const o=await t(); out.push('OK '+JSON.stringify(o).slice(0,120)); }catch(e){ out.push('ERR '+String(e).slice(0,110)); } }
return out;
