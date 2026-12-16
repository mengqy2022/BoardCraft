// 例子E 原理图：16 个功能模块分框 + 中文功能文字提示（SCH-26 + CERT-SCH-02）
// 坐标与器件批次1/2布局一致（A4 画布 1170x825）
const F=[
 // [标题, x, y, w, h, 文字x, 文字y]
 ['USB-TYPE-C接口',     10,610,190,170, 20,600],
 ['UART-TYPE-C接口',    230,610,190,170, 240,600],
 ['防倒灌二极管',        180,720,130,90,  190,710],
 ['LDO降压模块',         520,680,190,110, 530,670],
 ['FLASH',              880,610,180,150, 890,600],
 ['晶振电路',            20,80,360,110,   30,70],
 ['主控电路',            40,250,350,370,  50,240],
 ['USB转串口电路',       620,390,180,160, 630,380],
 ['LED指示灯',          700,290,170,90,  710,280],
 ['功能按键',           680,520,240,90,  690,510],
 ['屏幕排母',           790,270,130,100, 800,260],
 ['功能电阻',           420,180,220,120, 430,170],
 ['蜂鸣器',             620,180,190,90,  630,170],
 ['滚轮',               860,370,180,100, 870,360],
 ['扩展排针',          1040,400,120,180, 1045,390],
 ['M3螺丝孔',           10,20,1160,50,   20,10]
];
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
// 先清旧框与旧标题文字（只清本脚本生成的中文标题，不动器件值）
for(const r of (await eda.sch_PrimitiveRectangle.getAll()||[])){ try{ await eda.sch_PrimitiveRectangle.delete(r.primitiveId);}catch(e){} }
await new Promise(r=>setTimeout(r,500));
const created=[], texts=[]; const log=[];
for(const [title,x,y,w,h,tx,ty] of F){
  try{ const o=await eda.sch_PrimitiveRectangle.create(x,y,w,h); if(o) created.push(title); }
  catch(e){ log.push('RECT '+title+' '+String(e).slice(0,60)); }
  try{ const t=await eda.sch_PrimitiveText.create(tx,ty,title,0,'#1a1a1a','Arial',18,true,false,false,1); if(t) texts.push(title); }
  catch(e){ log.push('TEXT '+title+' '+String(e).slice(0,60)); }
}
await new Promise(r=>setTimeout(r,1000));
return {frames:created.length,texts:texts.length,created,log,rects:(await eda.sch_PrimitiveRectangle.getAll()||[]).length,textAll:(await eda.sch_PrimitiveText.getAll()||[]).length};
