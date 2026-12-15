const ID={projectId:'f7a1e9c0ffbc195c1682e2424cb9c5b5b41acc019e5ff5b6b9f7d1a9af9afd12',schematicName:'Schematic1',pageName:'P1'};
const TARGETS=[{"des": "C1", "pin": "2", "net": "VBUS"}, {"des": "C2", "pin": "2", "net": "VBUS"}, {"des": "L1", "pin": "1", "net": "VBUS"}, {"des": "U1", "pin": "1", "net": "$1N18"}, {"des": "U1", "pin": "2", "net": "GND"}, {"des": "U1", "pin": "3", "net": "$1N21"}, {"des": "U1", "pin": "5", "net": "VBUS"}, {"des": "U2", "pin": "1", "net": "VBUS"}, {"des": "U2", "pin": "3", "net": "VBUS"}, {"des": "C6", "pin": "2", "net": "VBUS"}, {"des": "U5", "pin": "1", "net": "GND"}, {"des": "U5", "pin": "2", "net": "GND"}, {"des": "R8", "pin": "2", "net": "$1N69"}, {"des": "Q1", "pin": "3", "net": "$1N69"}, {"des": "R9", "pin": "2", "net": "$1N69"}, {"des": "U6", "pin": "4", "net": "+3V3"}, {"des": "U6", "pin": "5", "net": "+3V3"}, {"des": "U6", "pin": "6", "net": "+3V3"}, {"des": "U6", "pin": "7", "net": "+3V3"}, {"des": "SW1", "pin": "1", "net": "NRST"}, {"des": "SW1", "pin": "2", "net": "NRST"}, {"des": "SW1", "pin": "3", "net": "GND"}, {"des": "SW1", "pin": "4", "net": "GND"}, {"des": "SW2", "pin": "1", "net": "PA0"}, {"des": "SW2", "pin": "2", "net": "PA0"}, {"des": "SW3", "pin": "1", "net": "PA1"}, {"des": "SW3", "pin": "2", "net": "PA1"}, {"des": "SW4", "pin": "1", "net": "PA2"}, {"des": "SW4", "pin": "2", "net": "PA2"}, {"des": "SW4", "pin": "3", "net": "GND"}, {"des": "SW4", "pin": "4", "net": "GND"}, {"des": "U7", "pin": "7", "net": "$1N128"}, {"des": "U7", "pin": "9", "net": "GND"}, {"des": "C21", "pin": "1", "net": "GND"}, {"des": "R14", "pin": "2", "net": "$1N128"}, {"des": "C22", "pin": "1", "net": "$1N128"}, {"des": "Q2", "pin": "1", "net": "$1N128"}, {"des": "R17", "pin": "1", "net": "$1N150"}, {"des": "R16", "pin": "2", "net": "$1N134"}, {"des": "C25", "pin": "1", "net": "$1N134"}, {"des": "D2", "pin": "1", "net": "$1N134"}, {"des": "R19", "pin": "1", "net": "$1N147"}, {"des": "R20", "pin": "2", "net": "GP_FB"}, {"des": "R15", "pin": "1", "net": "$1N134"}, {"des": "U8", "pin": "3", "net": "PA5"}, {"des": "U8", "pin": "4", "net": "PA5"}, {"des": "U4", "pin": "1", "net": "$1N150"}, {"des": "U4", "pin": "2", "net": "$1N150"}, {"des": "U4", "pin": "5", "net": "$1N134"}, {"des": "U4", "pin": "6", "net": "$1N147"}, {"des": "U4", "pin": "7", "net": "$1N147"}, {"des": "U4", "pin": "8", "net": "GP_FB"}];
const key=(x,y)=>Math.round(x*2)+','+Math.round(y*2);
const comps=await eda.sch_PrimitiveComponent.getAll();
const occupied=new Set();
for(const c of comps){const ps=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);for(const p of ps||[])occupied.add(key(p.x,p.y));}
let added=0, missing=[];
for(const t of TARGETS){
  const c=comps.find(x=>x.designator===t.des);
  if(!c){missing.push({...t,why:'component'});continue;}
  const ps=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  const p=(ps||[]).find(q=>q.pinNumber===t.pin);
  if(!p){missing.push({...t,why:'pin'});continue;}
  const dirs=[[10,0],[-10,0],[0,10],[0,-10],[20,0],[-20,0]];
  let d=dirs.find(v=>!occupied.has(key(p.x+v[0],p.y+v[1])))||[10,0];
  const r=await eda.sch_SourcePrimitiveWire.add({...ID,net:t.net,line:[p.x,p.y,p.x+d[0],p.y+d[1]]});
  if(!r.ok)missing.push({...t,why:'wire',err:r.error});else added++;
}
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000});
return {targets:TARGETS.length,added:added,missing:missing};
