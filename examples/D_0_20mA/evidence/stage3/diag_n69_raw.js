const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const wires=await eda.sch_PrimitiveWire.getAll();
const hits=wires.filter(w=>w.net==='$1N69');
const raw=hits.map(w=>({id:w.primitiveId,net:w.net,line:w.line,attrs:w.attributes||w.attrs||null,keys:Object.keys(w)}));
const one=hits[0];
const obj=await eda.sch_PrimitiveWire.get(one.primitiveId);
const objDump={id:one.primitiveId,net:one.net,line:one.line,keys:Object.keys(obj||{})};
try{ objDump.netState=obj.getState_Net?obj.getState_Net():'n/a'; }catch(e){ objDump.netState='err:'+e; }
const nl=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const pick={};
for(const des of ['Q1','R8','R9','D1','L1','C1','C5','U1']){
  const c=nl.components[des];
  if(!c){ pick[des]='missing'; continue; }
  pick[des]={props:c.props,pinInfoMap:c.pinInfoMap};
}
return {count:wires.length, raw, objDump, pick, nets:Object.keys(nl.nets||{}).length};
