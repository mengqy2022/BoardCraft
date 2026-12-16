// 批次2：被动件、二极管、LED、按键、螺丝孔 —— 按16功能模块布局
const LIB='0819f05c4eef4c71ace90d822a990e87';
const D={
 C7177:'f9e070eb39964cae971d6e69e903bee9', C1591:'ac7072e4a0764739a31216c96ed3c9cc', C1647:'4b2c165d9f594f57bf63c4985105d701',
 C77320:'9f20c8fe67964d4cadbde890f3754b14', C191023:'f6ddb4d1896c48fb93741cc428d25950',
 C84263:'7d938e3f05d04ef7abb058b22e337109', C84264:'ffec3f6d6d7645debd8e107be396b5f1',
 C23186:'b5d09b57bc354a60b86d6a6308651647', C25804:'b948db94476e4027ac8953235755ec96',
 C21190:'18db11499a04403ba8c98e2f7a687fbc', C21189:'fc38f436091b49a696be03a7955956ed', C23204:'ce1219dadb7547899a17862f186fdf2a',
 C918859:'4c30afbb01c64816939dd9b4a741b132'
};
const N={C7177:'TAJA106K010RNJ',C1591:'CL10B104KB8NNNC',C1647:'CL10C180JB8NNNC',C77320:'BAT54CT',C191023:'1N5819WS_C191023',C84263:'NCD0603R1_C84263',C84264:'NCD0603C1',C23186:'0603WAF5101T5E',C25804:'0603WAF1002T5E',C21190:'0603WAF1001T5E',C21189:'0603WAF0000T5E',C23204:'0603WAF5600T5E',C918859:'PTS815SJK250SMTRLFS'};
const SCREW={uuid:'d63b4b8326ae494f801b866f551199ec',name:'M3'};
// [C编号或'@SCREW', 位号, x, y, rot]
const B=[
 // USB1/USB2 CC下拉 5.1k
 ['C23186','R1',40,640,90],['C23186','R2',40,600,90],['C23186','R3',260,640,90],['C23186','R4',260,600,90],
 // LDO 输入输出钽电容
 ['C7177','C1',540,700,0],['C7177','C2',660,700,0],
 // FLASH 去耦
 ['C1591','C3',960,620,0],
 // MCU 去耦 4颗 Near pin 16/32/48/64
 ['C1591','C4',120,320,0],['C1591','C5',220,320,0],['C1591','C6',120,600,0],['C1591','C7',220,600,0],
 // MCU 电源/模拟/复位相关
 ['C1591','C8',60,400,0],['C1591','C9',60,520,0],['C1591','C10',660,420,0],['C1591','C11',660,520,0],
 ['C1591','C12',360,400,0],['C1591','C13',420,240,0],
 // 晶振负载电容
 ['C1647','C17',40,120,0],['C1647','C18',120,120,0],['C1647','C19',270,120,0],['C1647','C20',330,120,0],
 // 滚轮去耦
 ['C1591','C14',880,400,0],['C1591','C15',950,400,0],['C1591','C16',1010,400,0],
 // 二极管
 ['C77320','D1',300,560,0],['C191023','D2',640,220,0],
 // LED
 ['C84263','LED1',780,320,0],['C84264','LED2',840,320,0],
 // 电阻 10k/1k/0R/560R
 ['C25804','R5',640,320,0],['C25804','R8',440,200,0],['C25804','R9',440,560,0],['C25804','R10',500,200,0],['C25804','R14',500,560,0],
 ['C21190','R6',720,320,0],['C21190','R7',760,320,0],
 ['C21189','R11',560,200,0],['C21189','R12',600,200,0],
 ['C23204','R13',700,220,0],['C23204','R15',760,220,0],
 // 按键
 ['C918859','SW1',700,560,0],['C918859','SW2',780,560,0],['C918859','SW3',860,560,0],
 // M3螺丝孔
 ['@SCREW','SCREW1',30,790,0],['@SCREW','SCREW2',1140,790,0],['@SCREW','SCREW3',30,40,0],['@SCREW','SCREW4',1140,40,0]
];
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const log=[]; let ok=0,desOk=0;
for(const [c,des,x,y,rot] of B){
  try{
    const isS=c==='@SCREW';
    const ref=isS?SCREW:{libraryUuid:LIB,uuid:D[c],name:N[c]};
    const obj=await eda.sch_PrimitiveComponent.create(ref,x,y,undefined,rot,false,true,!isS);
    if(!obj){log.push('NULL '+des);continue;}
    ok++;
    try{obj.setState_Designator(des);await obj.done();desOk++;}catch(e){log.push('DES '+des+' '+e.message);}
  }catch(e){log.push('CREATE '+des+' '+String(e).slice(0,90));}
}
await new Promise(r=>setTimeout(r,1200));
const all=await eda.sch_PrimitiveComponent.getAll();
return {requested:B.length,created:ok,designatorsSet:desOk,log,total:all?all.length:0};
