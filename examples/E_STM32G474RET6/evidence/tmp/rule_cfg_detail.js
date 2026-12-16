const cfg=await eda.pcb_Drc.getCurrentRuleConfiguration();
const s=JSON.stringify(cfg);
// find rules mentioning Import/Netlist/DRC options
const out={};
function rec(o,p){ if(o&&typeof o==='object') for(const k in o){
  if(/import|netlist|check|drc|ignore|enable/i.test(k)) out[p+k]=JSON.stringify(o[k]).slice(0,200);
  if(typeof o[k]==='object') rec(o[k],p+k+'.');
}}
rec(cfg,'');
return {keys:Object.keys(cfg),matches:out};
