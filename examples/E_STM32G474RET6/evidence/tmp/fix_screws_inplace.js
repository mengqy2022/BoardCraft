const K=39.3701;
// remove the 4 standalone duplicate pads I created
const dupIds=['c424d8336e00092d','ab9d96f3a06cbf89','7b1409c6b0f88705','5e483af0f0c5843a'];
await eda.pcb_PrimitivePad.delete(dupIds);
// convert each screw component's own 2 SMD pads into a single NPTH hole:
// pad[0] -> NPTH hole at component center; pad[1] -> move off to a tiny hole far away? 
// Better: delete pad[1], convert pad[0] to hole at center with layer 12.
const comps=await eda.pcb_PrimitiveComponent.getAll();
const log=[];
for(const c of comps){ if(!/^SCREW/.test(c.designator)) continue;
  const pid=c.getState_PrimitiveId();
  const pins=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(pid);
  const holeD=3.2*K;
  // keep first pin, make it an NPTH hole at component center
  const keepId=pins[0].getState_PrimitiveId();
  await eda.pcb_PrimitivePad.modify(keepId,{layer:12,x:c.getState_X(),y:c.getState_Y(),pad:['ELLIPSE',holeD,holeD],hole:['ROUND',holeD],metallization:false,net:''});
  // delete the rest
  const delIds=pins.slice(1).map(p=>p.getState_PrimitiveId());
  if(delIds.length) await eda.pcb_PrimitivePad.delete(delIds);
  log.push(c.designator+':kept='+keepId+':del='+delIds.length);
}
await eda.pcb_Document.save();
return log;
