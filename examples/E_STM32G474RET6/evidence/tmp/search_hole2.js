const out={};
const kws=['HOLE','hole','Mounting','M3螺丝','NPTH',' FIXED','3.2mm'];
for(const k of kws){
  try{ const s=await eda.lib_Footprint.search(k,undefined,undefined,undefined,30,1); out[k]=(s||[]).map(f=>({n:f.name,u:f.uuid})).slice(0,15); }catch(e){out[k]='ERR '+String(e).slice(0,40);}
}
// also lib_Device search exact names
try{ const s=await eda.lib_Device.search('MountingHole'); out.devMount=(s||[]).map(d=>({n:d.name,fp:d.footprint&&d.footprint.name})).slice(0,15);}catch(e){out.devMount='ERR';}
return out;
