// 端口v2批次5 - 端口贴引脚、安全区内
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const T=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(T);
const A=[[85, 415, "PA6"], [1070, 535, "PA6"], [320, 570, "EXT_BAT"], [1120, 575, "EXT_BAT"], [115, 675, "CC1"], [39.99999999999999, 660, "CC1"], [335, 675, "CC2"], [260, 660, "CC2"]];
let ok=0;
for(const [x,y,n] of A){try{await eda.sch_PrimitiveComponent.createNetPort('BI',n,x,y,0,false);ok++;}catch(e){}}
return {requested:A.length,ok};