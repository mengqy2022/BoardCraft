const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const job=await eda.pcb_Document.startAutoRouting({
  optimization:2,
  existingPrimitiveMode:'keep',
  engineConfig:{
    grid:{pitch:10},
    rules:{clearance:8,width:8,via:{d:24,h:12}},
    layers:[{id:1,use:'signal',dir:'H'},{id:2,use:'signal',dir:'V'}],
    classes:[{nets:['*'],width:8,priority:1}],
    rounds:2,pfPasses:4,keepExisting:true
  }
});
return job;
