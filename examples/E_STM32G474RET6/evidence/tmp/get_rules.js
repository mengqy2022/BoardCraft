const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,600));
const cfg=await eda.pcb_Drc.getCurrentRuleConfiguration();
const nr=await eda.pcb_Drc.getNetRules();
return {cfgKeys:cfg?Object.keys(cfg):[],cfg:JSON.stringify(cfg).slice(0,3000),netRules:JSON.stringify(nr).slice(0,1000)};
