const comps=await eda.pcb_PrimitiveComponent.getAll();
const AUTH=__CLI__.args.nets;
const NC=new Set(__CLI__.args.nc);
let changed=0,matched=0,setNoNet=0;
const log=[];
for(const c of comps){
  const des=c.designator;
  const pins=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId());
  for(const p of (pins||[])){
    const pid=p.getState_PrimitiveId();
    const num=p.getState_PadNumber();
    const key=des+'.'+num;
    const cur=p.getState_Net()||'';
    let target=null;
    if(AUTH[key]!==undefined) target=AUTH[key];
    else if(NC.has(key)) target='';
    if(target===null) continue;
    matched++;
    if(target!==cur){
      await eda.pcb_PrimitivePad.modify(pid,{net:target});
      changed++;
      if(log.length<30) log.push(key+': "'+cur+'" -> "'+target+'"');
    }
  }
}
await eda.pcb_Document.save();
return {matched,changed,log};
