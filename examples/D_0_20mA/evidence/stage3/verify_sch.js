// 原理图复核
const S=(await eda.dmt_Sch.getAllSchematicsInfo ? await eda.dmt_Sch.getAllSchematicsInfo() : []);
let doc=null;
try{
  const list=await eda.dmt_Sch.getAllSchematicsInfo();
  for(const s of list){ if(s.name&&s.name.indexOf('原理图')>=0){ doc=s; break; } }
  if(!doc && list.length) doc=list[0];
}catch(e){}
let res={docs:S.length, picked:doc&&doc.name};
if(doc){
  const TAB=await eda.dmt_EditorControl.openDocument(doc.uuid);
  await eda.dmt_EditorControl.activateDocument(TAB);
  const drc=await eda.sch_Drc.check(true,false,true);
  const arr=Array.isArray(drc)?drc:[];
  let items=0; const detail=[];
  for(const g of arr){ const its=g&&g.list; if(!Array.isArray(its))continue; for(const it of its){ const l=it&&it.list; const n=(Array.isArray(l)?l.length:0); items+=n; if(n) detail.push({g:g.name,sub:it.name,n}); } }
  res.drcGroups=arr.length; res.drcItems=items; res.detail=detail;
  res.netlistLen=(await eda.sch_Net.getNetlist()||'').length;
}
return res;
