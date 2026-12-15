const ID={projectId:'18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461',schematicName:'Schematic1',pageName:'P1'};
await eda.sch_SourcePrimitiveComponent.remove({...ID,primitiveId:'31cb008fee1b85dc'});
await eda.sch_SourcePrimitiveComponent.remove({...ID,primitiveId:'f5d82ca89692e965'});
await eda.sch_SourcePrimitiveComponent.remove({...ID,primitiveId:'c1d9b0de588351a0'});

await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000});
return {stage:"00-clean", ok:true};
