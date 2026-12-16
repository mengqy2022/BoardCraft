// 例子E 原理图：批次1 - 核心器件（主控/USB/LDO/FLASH/CH340/编码器/晶振/排针排母）
const LIB='0819f05c4eef4c71ace90d822a990e87';
const D={
 C521608:{n:'STM32G474RET6',u:'1649f62e48644cf0a2967adb1911cf7b'},
 C2765186:{n:'TYPE-C 16PIN 2MD(073)',u:'45fb1c7fbc5b42ebbb9f47d092c4f3dc'},
 C5456874:{n:'CH213K',u:'11b7ac3f768147c385e38e3b17254086'},
 C347222:{n:'AMS1117-3.3_C347222',u:'714f35850cbf495ab636b53f32ca793c'},
 C2613930:{n:'W25Q128JVSIM',u:'9911fa9ee0ac41449a7e861eb377e648'},
 C2977777:{n:'CH340N',u:'325695eb60964188af26323ab2a1a9ff'},
 C2925423:{n:'SIQ-02FVS3',u:'9bdb4dbabdc245a082d241d517706a13'},
 C50980:{n:'2.54mm 2*20P直排针',u:'1e5c66ac745c4d85b8f12a2f86550e97'},
 C27438:{n:'2.54-1*8P母环保',u:'0a4d2569e740414d92321f53f6972245'},
 C2682775:{n:'X32258MOB4SI',u:'00de843983c34cd4b1b42d4790d88933'},
 C5213671:{n:'XKXGI-SUA-32.768K',u:'4d2327230e2241389d3b857496ab205f'},
 C94598:{n:'MLT-5020',u:'eaa27ecc5f5f4d1a9a44614901f7d4c3'},
 C431710:{n:'SS8050_C431710',u:'221cece08e22420d8887da6991e2e5a9'}
};
// [C编号, 位号, x, y, rotation]
const B=[
 ['C2765186','USB1',80,700,180],
 ['C2765186','USB2',300,700,180],
 ['C5456874','U1',235,760,0],
 ['C5456874','U2',455,760,0],
 ['C347222','U3',600,760,0],
 ['C2613930','U4',900,700,0],
 ['C521608','U5',180,450,0],
 ['C2977777','U6',700,470,0],
 ['C2925423','U7',900,470,0],
 ['C50980','H1',1100,480,0],
 ['C27438','P1',820,300,0],
 ['C2682775','X1',70,180,0],
 ['C5213671','X2',300,180,0],
 ['C94598','BUZZER1',700,180,0],
 ['C431710','Q1',820,180,0]
];
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const log=[];
let ok=0,desOk=0;
for(const [c,des,x,y,rot] of B){
  try{
    const obj=await eda.sch_PrimitiveComponent.create({libraryUuid:LIB,uuid:D[c].u,name:D[c].n},x,y,undefined,rot,false,true,true);
    if(!obj){log.push('NULL '+des);continue;}
    ok++;
    try{obj.setState_Designator(des);await obj.done();desOk++;}catch(e){log.push('DES '+des+' '+e.message);}
  }catch(e){log.push('CREATE '+des+' '+String(e).slice(0,90));}
}
await new Promise(r=>setTimeout(r,1000));
const all=await eda.sch_PrimitiveComponent.getAll();
return {requested:B.length,created:ok,designatorsSet:desOk,log,total:all?all.length:0};
