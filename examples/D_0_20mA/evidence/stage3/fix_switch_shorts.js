const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cs=await eda.sch_PrimitiveComponent.getAll();
const flags=cs.filter(c=>c.componentType==='netflag');
const wires=await eda.sch_PrimitiveWire.getAll();

// 策略：删除把 NRST 接到 GND 的桥接线（87b63ca1e503a07c 之类），改为把 GND 符号移动到 NRST 导线端点，
// 让符号引脚落在 NRST 导线上 -> 符号赋名 NRST? 不行，GND 与 NRST 不能同名。
// 正确做法：这两个点本来就是按键内部短接，SW1.pin1/pin2=NRST, pin3/pin4=GND，
// 但原工程 PCB 显示 SW1 pad1=NRST pad3=GND，说明原理图里 SW1 的 pin1 与 pin3 并非同一网络，
// 而是靠中间的导线连接（模拟按键按下接通）。原工程 DRC 通过，说明 EDA 允许这种画法。

// 先精确定位这两处的所有导线与符号
const spots=[{x:405,y:470,label:'SW1'},{x:510,y:400,label:'SW4'}];
const info=[];
for(const s of spots){
  const nearW=wires.filter(w=>{const L=w.line||[];for(let i=0;i<L.length;i+=2){if(Math.abs(L[i]-s.x)<=15&&Math.abs(L[i+1]-s.y)<=15)return true;}return false;})
    .map(w=>({id:w.primitiveId,net:w.net,line:w.line}));
  const nearF=flags.filter(f=>Math.abs(f.x-s.x)<=20&&Math.abs(f.y-s.y)<=20).map(f=>({id:f.primitiveId,name:f.name,x:f.x,y:f.y}));
  info.push({spot:s,nearW,nearF});
}
return info;
