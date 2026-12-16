const out={};
try{ const libs=await eda.lib_LibrariesList.getAllLibrariesList(); out.libs=(libs||[]).map(l=>({name:l.name||l.libName,uuid:l.uuid,type:l.libraryType||l.type})); }catch(e){out.libErr=String(e);}
// Try searchByProperties with footprint name patterns
try{
  const r=await eda.lib_Footprint.searchByProperties({},undefined,undefined,undefined,100,1);
  out.allFpCount=r&&r.total;
}catch(e){out.sbpErr=String(e);}
return out;
