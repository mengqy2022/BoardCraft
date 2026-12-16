const job=await eda.pcb_Document.startAutoRouting({
  optimization: EPCB_AutoRoutingOptimization.ULTRA_FAST,
  existingPrimitiveMode: EPCB_AutoRoutingExistingPrimitiveMode.REMOVE,
  engineConfig:{
    layers:[{id:1,dir:'V'},{id:2,dir:'H'}],
    classes:[{name:'PWR',nets:['+3V3','+5V','VBUS1','VBUS2','EXT_BAT'],width:20,priority:20}]
  }
});
return {jobId:job.jobId};
