const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,1200));
const r = await eda.sch_Drc.check(true,false,true);
const arr = Array.isArray(r)?r:(r&&r.groups)||[];
return { type: typeof r, isArray: Array.isArray(r), keys: r&&!Array.isArray(r)?Object.keys(r):[], raw: JSON.stringify(r).slice(0,1500), groups: arr.length };
