const NC=["USB1.A8","USB1.B8","USB1.B5","USB2.A8","USB2.B8","USB2.B5","U1.1","U2.1","D1.3","D2.1","Q1.3","R11.2","R12.1","U6.4","U5.2","U5.21","U5.22","U5.23","U5.24","U5.25","U5.26","U5.30","U5.33","U5.34","U5.35","U5.36","U5.37","U5.38","U5.39","U5.40","U5.41","U5.49","U5.50","U5.55","U5.56","U5.62"];
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo()).find(p=>p.parentSchematicUuid==='d78f37623881d384');
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cur=await eda.dmt_Project.getCurrentProjectInfo();
const ident={projectId:cur.uuid,schematicName:'Schematic2',pageName:'P1'};
// 构建 des -> [pinNumber -> pinId] 映射
const desMap={};
const comps=await eda.sch_PrimitiveComponent.getAll();
for(const c of (comps||[])){
  const d=c.getState_Designator(); if(!d)continue;
  const pid=c.getState_PrimitiveId();
  const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(pid);
  desMap[d]={pid,pins};
}
let ok=0,fail=[];
for(const ref of NC){
  const [des,pinNo]=ref.split('.');
  const c=desMap[des];
  if(!c){fail.push(ref+':nocomp');continue;}
  const pin=(c.pins||[]).find(p=>String(p.pinNumber)===pinNo);
  if(!pin){fail.push(ref+':nopin');continue;}
  try{
    const r=await eda.sch_SourcePin.setNoConnect({...ident,primitiveId:c.pid,pinId:pin.primitiveId,noConnect:true});
    if(r&&r.ok)ok++;else fail.push(ref+':'+(r?.error?.code||'false'));
  }catch(e){fail.push(ref+':'+String(e).slice(0,50));}
}
return {requested:NC.length,ok,fail:fail.slice(0,25),desCount:Object.keys(desMap).length,samplePin:desMap['U5']?.pins?.[0]};
