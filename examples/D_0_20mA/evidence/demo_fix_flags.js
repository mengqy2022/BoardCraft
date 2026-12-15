const ID={projectId:'18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461',schematicName:'Schematic1',pageName:'P1'};
const PTS=[[45.0, 755], [45.0, 645], [275, 740], [235, 740], [335, 710], [500, 740], [460, 740], [255, 590], [445, 590], [480, 590], [590, 735], [740, 755], [740, 725], [35, 325], [795, 420], [830, 420.0], [905.0, 495], [775, 305], [825, 305], [310, 165], [260, 90], [130, 90.0], [95.0, 90], [175, 90], [175, 170], [1015, 755], [1075, 440]];
const ids=await eda.sch_PrimitiveComponent.getAllPrimitiveId('netflag');
const found=[];
for(const id of ids){const c=await eda.sch_PrimitiveComponent.get(id);if(c)found.push({id:id,x:c.x,y:c.y,net:c.net,rotation:c.rotation,mirror:c.mirror});}
let moved=0, wired=0, skipped=0;
for(const p of PTS){
  const f=found.find(q=>Math.abs(q.x-p[0])<0.6&&Math.abs(q.y-p[1])<0.6);
  if(!f){skipped++;continue;}
  const nx=p[0]+10, ny=p[1];
  const rm=await eda.sch_SourcePrimitiveComponent.remove({...ID,primitiveId:f.id});
  if(!rm.ok) throw new Error('remove failed '+JSON.stringify(f));
  const type=(f.net==='GND')?'Ground':'Power';
  const add=await eda.sch_SourcePrimitiveComponent.addNetFlag({...ID,type:type,net:f.net||'',x:nx,y:ny,rotation:f.rotation,mirror:f.mirror});
  if(!add.ok) throw new Error('add failed '+JSON.stringify(f)+JSON.stringify(add));
  const w=await eda.sch_SourcePrimitiveWire.add({...ID,net:f.net||'',line:[p[0],p[1],nx,ny]});
  if(!w.ok) throw new Error('wire failed '+JSON.stringify(f)+JSON.stringify(w));
  moved++;wired++;
}
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000});
return {points:PTS.length,moved:moved,wired:wired,skipped:skipped,flags:(await eda.sch_PrimitiveComponent.getAllPrimitiveId('netflag')).length};
