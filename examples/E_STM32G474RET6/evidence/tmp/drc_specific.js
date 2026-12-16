const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const r = await eda.sch_Drc.check(true,false,true);
const special=(r||[]).filter(g=>g.rule!=='ONENETNAME');
return {count:special.length,special:JSON.parse(JSON.stringify(special)).slice(0,10)};
