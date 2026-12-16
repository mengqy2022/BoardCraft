const K=39.3701;
const comps=await eda.pcb_PrimitiveComponent.getAll();
const usb1=comps.find(c=>c.designator==='USB1');
if(!usb1) return {error:'USB1 not found'};
const pid=usb1.getState_PrimitiveId();
const before={x:usb1.getState_X(),y:usb1.getState_Y(),lock:usb1.getState_PrimitiveLock()};
// unlock first
await eda.pcb_PrimitiveComponent.modify(pid,{primitiveLock:false});
// move to 30mm, 5mm
await eda.pcb_PrimitiveComponent.modify(pid,{x:30*K,y:5*K,rotation:0});
// re-lock
await eda.pcb_PrimitiveComponent.modify(pid,{primitiveLock:true});
const refreshed=await eda.pcb_PrimitiveComponent.get(pid);
await eda.pcb_Document.save();
return {before,after:{xmm:+(refreshed.getState_X()/K).toFixed(3),ymm:+(refreshed.getState_Y()/K).toFixed(3),rotation:refreshed.getState_Rotation(),lock:refreshed.getState_PrimitiveLock()}};
