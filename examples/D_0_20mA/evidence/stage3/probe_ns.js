const out={};
const keys=Object.keys(eda).filter(k=>/layer/i.test(k));
out.layerKeys=keys;
for(const k of keys){
  const o=eda[k];
  out['m_'+k]=(o&&typeof o==='object')?Object.keys(o).filter(x=>typeof o[x]==='function'):typeof o;
}
return out;
