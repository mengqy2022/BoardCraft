await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000});
const net = await eda.sch_Netlist.getNetlist();
return net;
