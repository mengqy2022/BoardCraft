const ID={projectId:'f7a1e9c0ffbc195c1682e2424cb9c5b5b41acc019e5ff5b6b9f7d1a9af9afd12',schematicName:'Schematic1',pageName:'P1'};
const key=(x,y)=>Math.round(x*2)+','+Math.round(y*2);
const partIds=await eda.sch_PrimitiveComponent.getAllPrimitiveId('part');
const occupied=new Set();
for(const id of partIds){const ps=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(id);for(const p of ps||[])occupied.add(key(p.x,p.y));}
const flagIds=await eda.sch_PrimitiveComponent.getAllPrimitiveId('netflag');
let moved=0,skipped=0;
for(const id of flagIds){
  const f=await eda.sch_PrimitiveComponent.get(id);
  if(!f||!f.net){skipped++;continue;}
  const ps=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(id);
  if(!ps||!ps.length){skipped++;continue;}
  const px=ps[0].x, py=ps[0].y;
  if(!occupied.has(key(px,py))){skipped++;continue;}
  const nx=px+10, ny=py;
  const rm=await eda.sch_SourcePrimitiveComponent.remove({...ID,primitiveId:id});
  if(!rm.ok)throw new Error('remove '+id);
  const type=(f.net==='GND')?'Ground':'Power';
  const add=await eda.sch_SourcePrimitiveComponent.addNetFlag({...ID,type:type,net:f.net,x:nx,y:ny,rotation:f.rotation,mirror:f.mirror});
  if(!add.ok)throw new Error('add '+id+JSON.stringify(add));
  const w=await eda.sch_SourcePrimitiveWire.add({...ID,net:f.net,line:[px,py,nx,ny]});
  if(!w.ok)throw new Error('wire '+id+JSON.stringify(w));
  moved++;
}
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000});
return {partPins:occupied.size,flags:flagIds.length,moved:moved,skipped:skipped};
