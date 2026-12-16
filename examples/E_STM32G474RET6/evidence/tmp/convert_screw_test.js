const K=39.3701;
const comps=await eda.pcb_PrimitiveComponent.getAll();
const s3=comps.find(c=>c.designator==='SCREW3');
const pid=s3.getState_PrimitiveId();
const pins=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(pid);
const padIds=pins.map(p=>p.getState_PrimitiveId());
const del=await eda.pcb_PrimitivePad.delete(padIds);
// NPTH hole: 3.2mm drill, non-plated, layer=multi(12), pad ring = hole size (no copper ring, NPTH)
const holeD=3.2*K; // 126 mil
const pad=await eda.pcb_PrimitivePad.create(12,'1',s3.getState_X(),s3.getState_Y(),0,['ELLIPSE',holeD,holeD],'',['ROUND',holeD],0,0,0,false,0);
await eda.pcb_PrimitivePad.modify(pad.getState_PrimitiveId(),{primitiveLock:true}).catch(()=>{});
await eda.pcb_Document.save();
return {deleted:del,padCount:padIds.length,newPad:pad.getState_PrimitiveId(),xy:[pad.getState_X(),pad.getState_Y()]};
