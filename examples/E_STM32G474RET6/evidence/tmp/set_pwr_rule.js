const P=(await eda.dmt_Pcb.getAllPcbsInfo()).find(p=>p.name==='PCB2')||(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
// 1. 保存名为 PWR 的导线规则配置（20mil默认/10mil最小）
const cur=await eda.pcb_Drc.getCurrentRuleConfiguration();
const cfg=JSON.parse(JSON.stringify(cur.config));
const tr=cfg.Physics.Track.copperThickness1oz.form.data['1'];
tr.minValue=0.254; tr.defaultValue=0.508;  // 10mil/20mil
const saved=await eda.pcb_Drc.saveRuleConfiguration(cfg,'PWR',true);
// 2. 给 PWR_Class 类条目及其 sub 设置 Track 内联规则（20mil默认/10mil最小）
const nr=await eda.pcb_Drc.getNetRules();
const pwrTrack={minValue:0.254,defaultValue:0.508,maxValue:2.54,unit:'mm'};
let modified=0;
for(const r of nr){
  if(r.name==='PWR_Class'&&r.type==='netClass'){
    r.Track=pwrTrack;
    for(const s of (r.sub||[])) s.Track=pwrTrack;
    modified++;
  }
}
const overwritten=await eda.pcb_Drc.overwriteNetRules(nr);
await new Promise(r=>setTimeout(r,600));
const nr2=await eda.pcb_Drc.getNetRules();
const pwrEntry=nr2.find(r=>r.name==='PWR_Class');
return {savedPWRRule:saved,modified,overwritten,pwrTrack:pwrEntry?pwrEntry.Track:null,subCount:pwrEntry?pwrEntry.sub.length:0,classes:(await eda.pcb_Drc.getAllNetClasses()).map(c=>c.name)};
