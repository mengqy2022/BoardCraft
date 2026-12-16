const r1 = await eda.lib_Device.search('M3螺丝孔');
const r2 = await eda.lib_Device.search('M3');
const pick = (r) => (Array.isArray(r)?r:[]).slice(0,6).map(d=>({name:d.name,uuid:d.uuid,libraryUuid:d.libraryUuid,classification:d.classification}));
return {m3screw:pick(r1),m3:pick(r2)};
