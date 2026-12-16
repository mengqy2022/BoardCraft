const all = await eda.sch_PrimitiveComponent.getAll();
const screws = (all||[]).filter(c=>String(c.getState_Designator()||'').startsWith('SCREW')).map(c=>c.getState_Designator());
return {total:all?all.length:0, screws};
