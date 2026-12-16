// 端口v2批次1 - 端口贴引脚、安全区内
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const T=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(T);
const A=[[45.00000000000001, 645, "GND"], [115, 645, "GND"], [44.99999999999999, 750, "GND"], [115, 750, "GND"], [265, 645, "GND"], [335, 645, "GND"], [265, 750, "GND"], [335, 750, "GND"], [540, 750, "GND"], [795, 685, "GND"], [660, 470, "GND"], [85, 465, "GND"], [85, 305, "GND"], [275, 435, "GND"], [275, 595, "GND"], [980, 620, "GND"], [555, 700, "GND"], [675, 700, "GND"], [140, 320, "GND"], [240, 320, "GND"], [140, 600, "GND"], [240, 600, "GND"], [80, 400, "GND"], [80, 520, "GND"], [680, 420, "GND"], [680, 520, "GND"], [380, 400, "GND"], [440, 240, "GND"], [900, 400, "GND"], [970, 400, "GND"], [1030, 400, "GND"], [55, 120, "GND"], [135, 120, "GND"], [285, 120, "GND"], [345, 120, "GND"], [460, 560, "GND"], [680, 220, "GND"], [800, 320, "GND"], [860, 320, "GND"], [730, 570, "GND"], [810, 570, "GND"], [890, 570, "GND"], [820, 160, "GND"], [660, 220, "GND"], [800, 335, "GND"], [950, 500, "GND"], [850, 500, "GND"], [850, 490, "GND"], [540, 750, "+3V3"], [650, 750, "+3V3"]];
let ok=0;
for(const [x,y,n] of A){try{await eda.sch_PrimitiveComponent.createNetPort('BI',n,x,y,0,false);ok++;}catch(e){}}
return {requested:A.length,ok};