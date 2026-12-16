const K=39.3701;
const lines=await eda.pcb_PrimitiveLine.getAll();
const l=lines[0];
const methods=l?Object.getOwnPropertyNames(Object.getPrototypeOf(l)).filter(n=>n.startsWith('getState')):[];
// find a +3V3 track and dump its geometry
function net(x){try{return x.getState_Net&&x.getState_Net();}catch(e){return null;}}
function id(x){try{return x.getState_PrimitiveId&&x.getState_PrimitiveId();}catch(e){return null;}}
const pwr=lines.filter(x=>net(x)==='+3V3').slice(0,3).map(x=>{
  const o={id:id(x),net:net(x)};
  for(const m of methods){ if(/Point|Line|Start|End|Width|Layer/.test(m)){ try{o[m]=x[m]();}catch(e){} } }
  return o;
});
return {methods,count:lines.length,pwr};
