// Full DRC detail with object ids + pad->component mapping + board geometry
const drc = await eda.pcb_Drc.check(true,false,true);
const arr = Array.isArray(drc)?drc:[];
const errs=[];
for(const g of arr){
  for(const s of (g.list||[])){
    for(const e of (s.list||[])){
      errs.push({
        group:g.name, sub:s.name,
        o1type:e.errorObjType,
        o1id:e.obj1&&(e.obj1.primitiveId||e.obj1.id),
        o1suffix:e.obj1&&e.obj1.suffix,
        o1name:e.obj1&&(e.obj1.name||e.obj1.net||e.obj1.designator),
        o2id:e.obj2&&(e.obj2.primitiveId||e.obj2.id),
        o2suffix:e.obj2&&e.obj2.suffix,
        o2name:e.obj2&&(e.obj2.name||e.obj2.net||e.obj2.designator)
      });
    }
  }
}
// pad -> component map
const comps = await eda.pcb_PrimitiveComponent.getAll();
const compById={};
for(const c of comps){ try{ compById[c.getState_PrimitiveId?c.getState_PrimitiveId():c.primitiveId]=c.designator; }catch(e){} }
const padComp={};
const pads=await eda.pcb_PrimitivePad.getAll();
for(const p of pads){
  try{
    const pid=p.getState_PrimitiveId();
    const par=p.getState_ParentComponentPrimitiveId&&p.getState_ParentComponentPrimitiveId();
    padComp[pid]={parent:par, des:compById[par]||null, num:p.getState_PadNumber&&p.getState_PadNumber(), net:p.getState_Net&&p.getState_Net(), x:p.getState_X(), y:p.getState_Y()};
  }catch(e){}
}
const usbPads = Object.values(padComp).filter(v=>v.parent==='c91d3c099cdbea5ae' || v.des==='USB1'||v.des==='USB2');
return {errCount:errs.length, errs, compCount:comps.length, usbPads};
