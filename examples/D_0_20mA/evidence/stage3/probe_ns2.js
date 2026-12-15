const out={};
const L=eda.pcb_Layer;
let proto=L, depth=0, names=[];
while(proto && depth<4){
  names.push(Object.getOwnPropertyNames(proto));
  proto=Object.getPrototypeOf(proto); depth++;
}
out.protoChain=names;
const all=[].concat(...names);
out.methods=[...new Set(all)].filter(n=>typeof L[n]==='function');
// 尝试 getAllLayers 各种签名
const tries=[{}, {type:'signal'}, {filter:'all'}];
out.getAllLayers=[]
for(const t of tries){
  try{ const r=await L.getAllLayers(t); out.getAllLayers.push({arg:t, ok:true, isArr:Array.isArray(r), n:Array.isArray(r)?r.length:null, sample:Array.isArray(r)&&r[0]?JSON.parse(JSON.stringify(r[0])):String(r).slice(0,200)}); }
  catch(e){ out.getAllLayers.push({arg:t, ok:false, err:String(e).slice(0,200)}); }
}
// 尝试 setLayerInvisible 签名探测（用不存在的层号 9999 探测报错信息）
try{ const r=await L.setLayerInvisible(9999); out.setInvisible9999={ok:true,r:String(r).slice(0,200)}; }
catch(e){ out.setInvisible9999={ok:false,err:String(e).slice(0,250)}; }
try{ const r=await L.setLayerVisible(9999); out.setVisible9999={ok:true,r:String(r).slice(0,200)}; }
catch(e){ out.setVisible9999={ok:false,err:String(e).slice(0,250)}; }
return out;
