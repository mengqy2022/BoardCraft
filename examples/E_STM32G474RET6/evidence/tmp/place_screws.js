const LIB='0819f05c4eef4c71ace90d822a990e87';
const SCREW={uuid:'d63b4b8326ae494f801b866f551199ec',name:'M3'};
const B=[['SCREW1',30,790],['SCREW2',1140,790],['SCREW3',30,40],['SCREW4',1140,40]];
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const log=[]; let ok=0;
for(const [des,x,y] of B){
  try{
    const obj=await eda.sch_PrimitiveComponent.create(SCREW,x,y,undefined,0,false,false,true);
    if(!obj){log.push('NULL '+des);continue;}
    ok++;
    try{obj.setState_Designator(des);await obj.done();}catch(e){log.push('DES '+des+' '+e.message);}
  }catch(e){log.push('CREATE '+des+' '+String(e).slice(0,100));}
}
await new Promise(r=>setTimeout(r,600));
const all=await eda.sch_PrimitiveComponent.getAll();
return {requested:4,created:ok,log,total:all?all.length:0};
