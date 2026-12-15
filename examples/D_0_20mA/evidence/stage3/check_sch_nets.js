const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cs=await eda.sch_PrimitiveComponent.getAll();
const parts=cs.filter(c=>c.componentType==='part');
const TARGETS=[['C7','2','+3V3'],['C8','2','+3V3'],['C14','1','+3V3'],['R12','1','+3V3'],['R13','1','+3V3'],
 ['U2','5','+3V3'],['U5','3','+3V3'],['C3','2','+12V'],['C4','2','+12V'],['C13','2','+12V'],['D1','1','+12V'],
 ['Q1','2','+12V'],['R3','2','+12V'],['C6','1','GND'],['C18','2','GND'],['C19','1','GND'],['U2','2','GND'],
 ['X1','2','GND'],['X1','4','GND'],['U1','4','VBUS']];
const out=[];
for(const [des,pin,want] of TARGETS){
  const c=parts.find(x=>x.designator===des);
  if(!c){ out.push({des,pin,want,err:'no-comp'}); continue; }
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  const p=pins.find(x=>String(x.pinNumber||x.number||x.padNumber)===String(pin));
  out.push({des,pin,want,got:p?(p.net||'(empty)'):'no-pin',x:p?p.x:null,y:p?p.y:null});
}
const drc=await eda.sch_Drc.check(true,false,true);
return {targets:out, drcCount:drc.length, drcRules:drc.reduce((o,d)=>(o[d.rule]=(o[d.rule]||0)+1,o),{})};
