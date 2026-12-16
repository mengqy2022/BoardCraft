const all = await eda.sch_PrimitiveComponent.getAll();
const byDes = {};
for(const c of (all||[])){ const d=c.getState_Designator(); byDes[d]=(byDes[d]||0)+1; }
return {total:all?all.length:0, designators:byDes};
