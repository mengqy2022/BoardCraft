const comps = (await eda.sch_PrimitiveComponent.getAll()) || [];
const out = [];
let identity = null;
try {
  const cur = await eda.dmt_Project.getCurrentProjectInfo();
  const schs = await eda.dmt_Schematic.getAllSchematicsInfo();
  identity = { projectId: cur.uuid, schematicName: 'Schematic2', pageName: 'P1' };
} catch(e) {}
for (const c of comps) {
  const des = c.getState_Designator();
  const pid = c.getState_PrimitiveId();
  if (!des || !pid) continue;
  try {
    const r = await eda.sch_SourcePin.getGeometry({ projectId: identity.projectId, schematicName: 'Schematic2', pageName: 'P1', primitiveId: pid });
    const pins = (r && r.value) ? r.value : [];
    out.push({ des, x: c.getState_X(), y: c.getState_Y(), rot: c.getState_Rotation(),
      pins: pins.map(p => ({ n: p.pinNumber, name: p.pinName, x: p.x, y: p.y, side: p.side })) });
  } catch(e) { out.push({ des, error: String(e).slice(0,80) }); }
}
return { count: out.length, comps: out };
