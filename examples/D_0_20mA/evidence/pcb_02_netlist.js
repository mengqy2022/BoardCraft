await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000});
const nl = await eda.sch_Netlist.getNetlist();
const ok = await eda.pcb_Net.setNetlist('JLCEDA', nl);
const pcbNl = await eda.pcb_Net.getNetlist();
return {ok:ok, pcbNets: pcbNl && pcbNl.nets ? Object.keys(pcbNl.nets).length : null, keys: pcbNl ? Object.keys(pcbNl).slice(0,8) : []};
