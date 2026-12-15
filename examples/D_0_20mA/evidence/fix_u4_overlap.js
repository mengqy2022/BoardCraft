const ID={projectId:'f7a1e9c0ffbc195c1682e2424cb9c5b5b41acc019e5ff5b6b9f7d1a9af9afd12',schematicName:'Schematic1',pageName:'P1'};
// U4 part D moved left by 20 so OUT4 no longer sits exactly on Q1 base.
const r0=await eda.sch_SourcePrimitiveWire.remove({...ID,primitiveId:'d5e3b3c9ce4877db'});
const r1=await eda.sch_SourcePrimitiveWire.remove({...ID,primitiveId:'0957cba6a1dabee1'});
const mv=await eda.sch_SourcePrimitiveComponent.update({...ID,primitiveId:'45b5a95f048c7590',x:955,y:755});
const w1=await eda.sch_SourcePrimitiveWire.add({...ID,net:'',line:[915,765,905,765,905,765,905,755,905,755,905,765]});
const w2=await eda.sch_SourcePrimitiveWire.add({...ID,net:'',line:[915,745,935,685,935,685,890,684.9999999999999,890,684.9999999999999,935,685,935,685,950,685]});
const w3=await eda.sch_SourcePrimitiveWire.add({...ID,net:'$1N166',line:[995,755,1015,755]});
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000});
return {remove:[r0,r1],move:mv,add:[w1,w2,w3]};
