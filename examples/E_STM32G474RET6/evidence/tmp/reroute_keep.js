const job=await eda.pcb_Document.startAutoRouting({
  optimization: EPCB_AutoRoutingOptimization.COMPLETION,
  existingPrimitiveMode: EPCB_AutoRoutingExistingPrimitiveMode.KEEP,
  layers:[1,2]
});
return {jobId:job.jobId};
