const P=(await eda.dmt_Pcb.getAllPcbsInfo()).find(p=>p.name==='PCB2')||(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const nets=await eda.pcb_Net.getAllNetsName();
const pwrNets=['+5V','+3V3','VBUS1','VBUS2','VBAT','A3V3','VREF+'].filter(n=>nets.includes(n));
// 创建 PWR_Class 网络类
const created=await eda.pcb_Drc.createNetClass('PWR_Class',pwrNets,{r:255,g:0,b:0,alpha:1});
await new Promise(r=>setTimeout(r,600));
// 读取网络规则，给 PWR_Class 类条目设置 PWR 导线规则（20mil默认/10mil最小）
const nr=await eda.pcb_Drc.getNetRules();
const classes=await eda.pcb_Drc.getAllNetClasses();
return {created,pwrNets,netRulesBefore:nr.length,classes:JSON.parse(JSON.stringify(classes)).slice(0,3),netRulesSample:JSON.parse(JSON.stringify(nr)).slice(0,2)};
