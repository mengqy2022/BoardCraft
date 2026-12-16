// 测试：给 SPI_CS 网络两个引脚各加引出线+网络标签，看网表是否识别为同网
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const NET='SPI_CS';
const pts=[{x:795,y:715,s:'right'},{x:275,y:475,s:'right'}];
const log=[];
for(const p of pts){
  const ex=p.s==='right'?p.x+30:p.x-30;
  try{ await eda.sch_PrimitiveWire.create([[p.x,p.y,ex,p.y]],NET); log.push('wire '+p.x+','+p.y+'->'+ex); }catch(e){log.push('wireErr '+e.message);}
  try{ await eda.sch_PrimitiveAttribute.createNetLabel(ex,p.y,NET); log.push('label '+ex+','+p.y); }catch(e){log.push('labelErr '+e.message);}
}
await new Promise(r=>setTimeout(r,1200));
let netlist=null;
try{ const cur=await eda.dmt_Project.getCurrentProjectInfo(); const n=await eda.sch_Netlist.getNetlist(cur.uuid,'Schematic2','P1'); netlist=n; }catch(e){}
return {log,netSample:netlist?JSON.stringify(netlist).slice(0,1200):'none'};
