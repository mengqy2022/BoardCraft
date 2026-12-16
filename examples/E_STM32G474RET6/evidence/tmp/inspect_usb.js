const comps=await eda.pcb_PrimitiveComponent.getAll();
const out=[];
for(const c of comps){
  let des=''; try{des=c.designator||c.getState_Designator&&c.getState_Designator();}catch(e){}
  if(['USB1','USB2','SCREW1','SCREW3'].includes(des)){
    const pid=c.getState_PrimitiveId?c.getState_PrimitiveId():c.primitiveId;
    const keys=Object.getOwnPropertyNames(Object.getPrototypeOf(c)).filter(n=>n.startsWith('getState'));
    let fp=null,name=null,uuid=null;
    try{fp=c.getState_Footprint&&c.getState_Footprint();}catch(e){}
    try{name=c.getState_Name&&c.getState_Name();}catch(e){}
    // pads
    let pins=[];
    try{ pins=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(pid); }catch(e){}
    const pinData=pins.map(p=>{
      let num,n,x,y,net;
      try{num=p.getState_PadNumber();}catch(e){}
      try{n=p.getState_Net();}catch(e){}
      try{x=p.getState_X();y=p.getState_Y();}catch(e){}
      return {num,net,x:Math.round(x),y:Math.round(y)};
    });
    out.push({des,pid,name,fp,x:c.x,y:c.y,rot:c.rotation,locked:c.locked,keys:keys.filter(k=>/Footprint|Name|Device|Library|Lock|Rot|Layer/.test(k)),pinCount:pins.length,pins:pinData});
  }
}
return out;
