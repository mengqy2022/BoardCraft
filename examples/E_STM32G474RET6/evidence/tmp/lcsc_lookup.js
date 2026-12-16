const ids = ['C94598','C7177','C1591','C1647','C77320','C191023','C50980','C84263','C84264','C27438','C431710','C23186','C25804','C21190','C21189','C23204','C918859','C5456874','C347222','C2613930','C521608','C2977777','C2925423','C2765186','C2682775','C5213671'];
const out = [], errs = [];
for (const id of ids) {
  try {
    const r = await eda.lib_Device.getByLcscIds(id);
    if (r) out.push({ id, name: r.name, libraryUuid: r.libraryUuid, uuid: r.uuid,
      ref: r.ref || r.device?.ref || null, footprint: r.footprint || r.package || null,
      keys: Object.keys(r).slice(0,15) });
    else errs.push(id + ':null');
  } catch(e) { errs.push(id + ':' + String(e).slice(0,80)); }
}
return { found: out.length, total: ids.length, out, errs };
