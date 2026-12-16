const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const B=[['SCREW1(M3)',40,765],['SCREW2(M3)',1090,765],['SCREW3(M3)',40,30],['SCREW4(M3)',1090,30]];
let ok=0;
for(const [t,x,y] of B){ try{ const o=await eda.sch_PrimitiveText.create(x,y,t,0,'#444444','Arial',14,false); if(o)ok++; }catch(e){} }
await new Promise(r=>setTimeout(r,600));
return {created:ok,textAll:(await eda.sch_PrimitiveText.getAll()||[]).length};
