const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cur=await eda.pcb_Drc.getCurrentRuleConfiguration();
const cfg=JSON.parse(JSON.stringify(cur.config));
// 1. 线宽 copperThickness1oz: min 10mil=0.254mm, default 10mil
const tr=cfg.Physics.Track.copperThickness1oz.form.data['1'];
tr.minValue=0.254; tr.defaultValue=0.254;
// 2. 过孔: 外径 min 24mil=0.6096mm, 内径 min 12mil=0.3048mm
const via=cfg.Physics['Via Size'].viaSize.form;
via.viaOuterdiameterMin=0.6096; via.viaInnerdiameterMin=0.3048;
// 3. 安全间距 copperThickness1oz: Track-Track = 6mil=0.1524mm
const sp=cfg.Spacing['Safe Spacing'].copperThickness1oz.tables['1'].content;
// content[0] 是 Track 行只有一个值(Track-Track)
if(sp[0]&&sp[0][0]!==undefined) sp[0][0]=0.1524;
const ok=await eda.pcb_Drc.overwriteCurrentRuleConfiguration(cfg);
await new Promise(r=>setTimeout(r,600));
const after=await eda.pcb_Drc.getCurrentRuleConfiguration();
return {ok, trackMin:after.config.Physics.Track.copperThickness1oz.form.data['1'].minValue,
  viaOutMin:after.config.Physics['Via Size'].viaSize.form.viaOuterdiameterMin,
  viaInMin:after.config.Physics['Via Size'].viaSize.form.viaInnerdiameterMin,
  spacingTT:after.config.Spacing['Safe Spacing'].copperThickness1oz.tables['1'].content[0][0]};
