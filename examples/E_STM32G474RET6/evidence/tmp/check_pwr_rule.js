let cfg=null,nr=null,classes=null;
try{cfg=await eda.pcb_Drc.getCurrentRuleConfiguration();}catch(e){}
try{nr=await eda.pcb_Drc.getNetRules();}catch(e){}
try{classes=await eda.pcb_Drc.getAllNetClasses();}catch(e){}
const pwr=nr&&nr.find?nr.filter(r=>/PWR|3V3|5V|VBUS/.test(JSON.stringify(r))):null;
return {hasCfg:!!cfg,netRulesCount:nr&&nr.length,classes:classes&&JSON.parse(JSON.stringify(classes)).slice(0,5),pwrRules:pwr&&JSON.parse(JSON.stringify(pwr)).slice(0,20)};
