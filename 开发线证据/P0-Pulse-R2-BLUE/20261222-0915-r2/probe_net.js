const J=o=>JSON.parse(JSON.stringify(o));
const schs=await eda.dmt_Schematic.getAllSchematicsInfo();
const S=schs[0];
const T=await eda.dmt_EditorControl.openDocument(S.page[0].uuid);
await eda.dmt_EditorControl.activateDocument(T);
await new Promise(r=>setTimeout(r,600));
const sn=J(await eda.sch_Netlist.getNetlist());
const sd=J(await eda.sch_Drc.check(true,false,true));
return {sch_uuid:S.uuid,net_keys:Object.keys(sn).slice(0,8),net_sample:JSON.stringify(sn).slice(0,500),sch_drc:sd};
