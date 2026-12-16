const pours=await eda.pcb_PrimitivePour.getAll();
let poured=[];
try{poured=await eda.pcb_PrimitivePour.rebuildAllCopperRegions();}catch(e){}
return {pourCount:pours.length,pours:pours.map(p=>({id:p.getState_PrimitiveId(),net:p.getState_Net(),layer:p.getState_Layer(),name:p.getState_PourName()})),pouredCount:poured.length,poured:poured.map(p=>{try{return {net:p.getState_Net&&p.getState_Net(),layer:p.getState_Layer&&p.getState_Layer()};}catch(e){return {};}})};
