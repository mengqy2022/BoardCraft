const pads = await eda.pcb_PrimitivePad.getAll();
const sample = pads[0];
const methods = sample ? Object.getOwnPropertyNames(Object.getPrototypeOf(sample)).filter(n=>n.startsWith('getState')||n.startsWith('get')) : [];
const targets = ['c91d3c099cdbea5ae42','c91d3c099cdbea5ae28','c91d3c099cdbea5ae44','c91d3c099cdbea5ae39','add00c41207e465ce7','5d958789b960bda4e7'];
function sid(p){ try{return p.getState_PrimitiveId();}catch(e){return p.primitiveId||p.id;} }
function net(p){ try{return p.getState_Net();}catch(e){return p.net;} }
function xy(p){ try{return [p.getState_X(),p.getState_Y()];}catch(e){return [p.x,p.y];} }
const found = pads.filter(p=>targets.includes(sid(p))).map(p=>({id:sid(p),net:net(p),xy:xy(p),parent:(()=>{try{return p.getState_ParentComponentPrimitiveId();}catch(e){return null;}})()}));
// all +3V3 and BUZZER pads
const relevant = pads.filter(p=>net(p)==='+3V3'||net(p)==='BUZZER').map(p=>({id:sid(p),net:net(p),xy:xy(p)}));
return {padCount:pads.length, methods, found, relevant};
