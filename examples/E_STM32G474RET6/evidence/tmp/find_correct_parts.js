const out={};
// USB part from BOM
try{ out.usb=await eda.lib_Device.getByLcscIds(['C2765186']); }catch(e){out.usbErr=String(e);}
// Search M3 mounting hole candidates
try{
  const s1=await eda.lib_Device.search('M3');
  out.m3search=(s1||[]).slice(0,25).map(d=>({name:d.name,uuid:d.uuid,lib:d.libraryUuid,footprint:d.footprint&&(d.footprint.name||d.footprint)}));
}catch(e){out.m3searchErr=String(e);}
try{
  const s2=await eda.lib_Device.search(' mounting hole');
  out.mountsearch=(s2||[]).slice(0,20).map(d=>({name:d.name,uuid:d.uuid,footprint:d.footprint&&(d.footprint.name||d.footprint)}));
}catch(e){out.mountsearchErr=String(e);}
return out;
