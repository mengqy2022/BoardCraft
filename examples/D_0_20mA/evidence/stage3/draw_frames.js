// 例子D 原理图功能分框（SCH-26）
const FRAMES={"TYPE-C接口": [52.0, 763.0, 154.0, 116.0], "DC-DC升压电路": [207, 808, 321, 116], "LDO降压电路": [227, 648, 281, 66], "USB转串口电路": [602, 783, 146, 86], "OLED显示屏幕": [597, 633, 56, 56], "分立器件电流输出电路": [822, 783, 316, 191], "主控电路": [7, 443, 281, 221], "功能按键": [377, 518, 161, 126], "晶振电路": [362, 313, 181, 66], "集成芯片电流输出电路": [742, 523, 361, 231], "集成芯片": [577, 523, 151, 126], "电压采集电路": [7.0, 193.0, 224.0, 111.0], "ADC": [232.0, 148.0, 56.0, 56.0], "M3螺丝孔": [352, 175, 101, 111]};
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const log=[];
for(const r of (await eda.sch_PrimitiveRectangle.getAll()||[])){ try{ await eda.sch_PrimitiveRectangle.delete(r.primitiveId); log.push('DEL '+r.topLeftX+','+r.topLeftY); }catch(e){} }
await new Promise(r=>setTimeout(r,600));
const created=[];
for(const k of Object.keys(FRAMES)){
  const f=FRAMES[k];
  try{ const o=await eda.sch_PrimitiveRectangle.create(f[0],f[1],f[2],f[3]);
       if(o) created.push(k+' ('+f[0]+','+f[1]+','+f[2]+','+f[3]+')');
  }catch(e){ log.push('FAIL '+k+' '+String(e).slice(0,90)); }
}
await new Promise(r=>setTimeout(r,1200));
const all=await eda.sch_PrimitiveRectangle.getAll();
const sample=all&&all[0]?Object.keys(all[0]):[];
const drc=await eda.sch_Drc.check(true,false,true);
return {created,log,rects:Array.isArray(all)?all.length:0,sampleKeys:sample,one:all&&all[0]?JSON.parse(JSON.stringify(all[0])):null,drcGroups:Array.isArray(drc)?drc.length:0};