// 端口v4批次4 - 边界避让
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const T=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(T);
const A=[[775, 305, "TFT_SDA"], [60, 505, "TFT_RES"], [775, 295, "TFT_RES"], [60, 515, "TFT_DC"], [775, 285, "TFT_DC"], [60, 525, "TFT_CS"], [775, 275, "TFT_CS"], [60, 535, "TFT_BLK"], [775, 265, "TFT_BLK"], [60, 495, "PA0"], [725, 570, "PA0"], [1045, 575, "PA0"], [60, 485, "PA1"], [1045, 565, "PA1"], [60, 475, "PA2"], [1045, 555, "PA2"], [60, 445, "PA3"], [1045, 545, "PA3"], [60, 435, "PA4"], [1105, 545, "PA4"], [60, 415, "PA6"], [1045, 535, "PA6"], [345, 570, "EXT_BAT"], [1105, 575, "EXT_BAT"], [140, 675, "CC1"], [65.0, 660, "CC1"], [360, 675, "CC2"], [285, 660, "CC2"]];
let ok=0;
for(const [x,y,n] of A){try{await eda.sch_PrimitiveComponent.createNetPort('BI',n,x,y,0,false);ok++;}catch(e){}}
return {requested:A.length,ok};