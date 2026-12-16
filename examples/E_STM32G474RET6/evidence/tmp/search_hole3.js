const out={};
const kws=['安装孔','固定孔','螺丝','螺钉','copper','定位孔','M2','M4','3.2','3mm','孔'];
for(const k of kws){
  try{ const s=await eda.lib_Device.search(k); out['d_'+k]=(s||[]).slice(0,12).map(d=>d.name+'|'+(d.footprint&&d.footprint.name||'')); }catch(e){out['d_'+k]='ERR';}
  try{ const s=await eda.lib_Footprint.search(k,undefined,undefined,undefined,20,1); out['f_'+k]=(s||[]).slice(0,12).map(f=>f.name); }catch(e){out['f_'+k]='ERR';}
}
return out;
