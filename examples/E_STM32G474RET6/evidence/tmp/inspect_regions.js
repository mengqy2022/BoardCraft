const K=39.3701;
let regions=[];
try{regions=await eda.pcb_PrimitiveRegion.getAll();}catch(e){return {err:String(e)};}
const out=regions.filter(r=>{
  let id='';try{id=r.getState_PrimitiveId&&r.getState_PrimitiveId()||'';}catch(e){}
  return /e53e40|e53e41|e54e40|e54e41/.test(id);
}).map(r=>{
  let id='',layer=null,pts=null,type=null;
  try{id=r.getState_PrimitiveId();}catch(e){}
  try{layer=r.getState_Layer();}catch(e){}
  try{pts=r.getState_PointArray&&r.getState_PointArray();}catch(e){}
  try{type=r.getState_RegionRuleType&&r.getState_RegionRuleType();}catch(e){}
  return {id,layer,type,pts:JSON.stringify(pts).slice(0,300)};
});
return {regionCount:regions.length,found:out};
