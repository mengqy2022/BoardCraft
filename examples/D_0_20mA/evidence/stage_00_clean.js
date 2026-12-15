const ID={projectId:'f7a1e9c0ffbc195c1682e2424cb9c5b5b41acc019e5ff5b6b9f7d1a9af9afd12',schematicName:'Schematic1',pageName:'P1'};
await eda.sch_SourcePrimitiveComponent.remove({...ID,primitiveId:'31cb008fee1b85dc'});
await eda.sch_SourcePrimitiveComponent.remove({...ID,primitiveId:'f5d82ca89692e965'});
await eda.sch_SourcePrimitiveComponent.remove({...ID,primitiveId:'c1d9b0de588351a0'});

await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000});
return {stage:"00-clean", ok:true};
