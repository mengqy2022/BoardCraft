await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,2000));
const rat=await eda.pcb_Document.getRatlines({limit:200});
const drc=await eda.pcb_Drc.check(true,false,true);
const arr=Array.isArray(drc)?drc:[];
const details=[];
for(const g of arr){
  for(const s of (g.list||[])){
    for(const e of (s.list||[]).slice(0,2)){
      details.push({group:g.name,sub:s.name,type:e.errorObjType,p1:e.obj1&&e.obj1.suffix,p2:e.obj2&&e.obj2.suffix});
    }
  }
}
return {rats:JSON.parse(JSON.stringify(rat.items)),drcDetails:details.slice(0,15)};
