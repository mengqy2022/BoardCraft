// Dry run: map each pad to authoritative net; report coverage
const comps=await eda.pcb_PrimitiveComponent.getAll();
const AUTH=__CLI__.args.nets; // designator.padnumber -> net
const NC=__CLI__.args.nc;
let matched=0,unmatched=[],wrong=0;
for(const c of comps){
  const des=c.designator;
  const pins=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId());
  for(const p of (pins||[])){
    const num=p.getState_PadNumber();
    const key=des+'.'+num;
    const target=AUTH[key];
    const cur=p.getState_Net()||'';
    if(target){
      matched++;
      if(cur!==target) wrong++;
    } else {
      unmatched.push(key+' (cur='+cur+')');
    }
  }
}
return {totalComps:comps.length,matched,wrong,unmatchedCount:unmatched.length,unmatched:unmatched.slice(0,40)};
