const K=39.3701;
const comps=await eda.pcb_PrimitiveComponent.getAll();
const out=[];
for(const c of comps.filter(x=>['USB1','USB2'].includes(x.designator))){
  const pid=c.getState_PrimitiveId();
  const pins=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(pid);
  out.push({des:c.designator,pins:pins.map(p=>({id:p.getState_PrimitiveId(),num:p.getState_PadNumber(),net:p.getState_Net()}))});
}
// check GND net exists among pads
const pads=await eda.pcb_PrimitivePad.getAll();
const gndCount=pads.filter(p=>p.getState_Net()==='GND').length;
return {usb:out,gndPadCount:gndCount};
