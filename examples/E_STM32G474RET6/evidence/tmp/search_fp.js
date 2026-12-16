const out={};
try{ const s=await eda.lib_Footprint.search('M3',undefined,undefined,undefined,50,1); out.search=(s||[]).map(f=>({name:f.name,uuid:f.uuid,lib:f.libraryUuid})); }catch(e){out.err1=String(e);}
try{ const s=await eda.lib_Footprint.search('MountingHole',undefined,undefined,undefined,50,1); out.mount=(s||[]).map(f=>({name:f.name,uuid:f.uuid,lib:f.libraryUuid})); }catch(e){out.err2=String(e);}
try{ const s=await eda.lib_Footprint.search('螺丝孔',undefined,undefined,undefined,50,1); out.cn=(s||[]).map(f=>({name:f.name,uuid:f.uuid,lib:f.libraryUuid})); }catch(e){out.err3=String(e);}
return out;
