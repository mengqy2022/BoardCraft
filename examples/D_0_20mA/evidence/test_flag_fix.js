const ID={projectId:'f7a1e9c0ffbc195c1682e2424cb9c5b5b41acc019e5ff5b6b9f7d1a9af9afd12',schematicName:'Schematic1',pageName:'P1'};
const ids=await eda.sch_PrimitiveComponent.getAllPrimitiveId('netflag');
let target=null;
for(const id of ids){const c=await eda.sch_PrimitiveComponent.get(id);if(c&&Math.abs(c.x-235)<1&&Math.abs(c.y-740)<1){target=c;break;}}
if(!target) throw new Error('netflag not found');
const rm=await eda.sch_SourcePrimitiveComponent.remove({...ID,primitiveId:target.primitiveId});
const add=await eda.sch_SourcePrimitiveComponent.addNetFlag({...ID,type:'Ground',net:'GND',x:245,y:740,rotation:target.rotation,mirror:target.mirror});
const wire=await eda.sch_SourcePrimitiveWire.add({...ID,net:'GND',line:[235,740,245,740]});
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000});
return {target:{id:target.primitiveId,net:target.net,rotation:target.rotation},rm,add,wire};
