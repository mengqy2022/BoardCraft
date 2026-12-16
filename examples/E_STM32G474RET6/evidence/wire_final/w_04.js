// 最终导线批次4
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const T=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(T);
const A=[[800, 305, 775, 305, "TFT_SDA"], [85, 505, 60, 505, "TFT_RES"], [800, 295, 775, 295, "TFT_RES"], [85, 515, 60, 515, "TFT_DC"], [800, 285, 775, 285, "TFT_DC"], [85, 525, 60, 525, "TFT_CS"], [800, 275, 775, 275, "TFT_CS"], [85, 535, 60, 535, "TFT_BLK"], [800, 265, 775, 265, "TFT_BLK"], [85, 495, 60, 495, "PA0"], [750, 570, 725, 570, "PA0"], [1070, 575, 1045, 575, "PA0"], [85, 485, 60, 485, "PA1"], [1070, 565, 1045, 565, "PA1"], [85, 475, 60, 475, "PA2"], [1070, 555, 1045, 555, "PA2"], [85, 445, 60, 445, "PA3"], [1070, 545, 1045, 545, "PA3"], [85, 435, 60, 435, "PA4"], [1130, 545, 1105, 545, "PA4"], [85, 415, 60, 415, "PA6"], [1070, 535, 1045, 535, "PA6"], [320, 570, 345, 570, "EXT_BAT"], [1130, 575, 1105, 575, "EXT_BAT"], [115, 675, 140, 675, "CC1"], [39.99999999999999, 660, 65.0, 660, "CC1"], [335, 675, 360, 675, "CC2"], [260, 660, 285, 660, "CC2"]];
let ok=0;
for(const [x1,y1,x2,y2,n] of A){try{await eda.sch_PrimitiveWire.create([[x1,y1,x2,y2]],n);ok++;}catch(e){}}
return {requested:A.length,ok};