const P=(await eda.dmt_Schematic.getAllSchematicsInfo());
const pages=[];
for(const s of P){ for(const pg of (s.page||[])) pages.push({schem:s.name,page:pg.name,uuid:pg.uuid}); }
return {schematics:P.map(s=>({name:s.name,pages:(s.page||[]).length})),pages};
