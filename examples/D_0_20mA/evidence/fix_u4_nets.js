const ID={projectId:'f7a1e9c0ffbc195c1682e2424cb9c5b5b41acc019e5ff5b6b9f7d1a9af9afd12',schematicName:'Schematic1',pageName:'P1'};
const TARGETS=[{des:'U4',pin:'5',net:'$1N134'},{des:'U4',pin:'6',net:'$1N147'},{des:'U4',pin:'7',net:'$1N147'},{des:'U4',pin:'8',net:'GP_FB'}];
const comps=await eda.sch_PrimitiveComponent.getAll();
let added=0,missing=[];
for(const t of TARGETS){
  let done=false;
  for(const c of comps.filter(x=>x.designator===t.des)){
    const ps=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
    const p=(ps||[]).find(q=>q.pinNumber===t.pin);
    if(!p)continue;
    const d=[[10,0],[-10,0],[0,10],[0,-10]].find(v=>Math.abs(p.x+v[0]-c.x)>0||Math.abs(p.y+v[1]-c.y)>0)||[10,0];
    const r=await eda.sch_SourcePrimitiveWire.add({...ID,net:t.net,line:[p.x,p.y,p.x+d[0],p.y+d[1]]});
    if(r.ok){added++;done=true;break;}
    missing.push({...t,err:r.error});
  }
  if(!done&&!missing.some(m=>m.des===t.des&&m.pin===t.pin))missing.push({...t,why:'pin'});
}
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000});
return {added:added,missing:missing};
