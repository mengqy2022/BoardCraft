const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const sys=await eda.lib_LibrariesList.getSystemLibraryUuid();
let ds=[];
try{ds=await eda.lib_Footprint.searchByProperties({name:'M3螺丝'},undefined,undefined,undefined,5,1);}catch(e){}
if(!ds||!ds.length){try{ds=await eda.lib_Footprint.search('M3螺丝',5,1);}catch(e){}}
if(!ds||!ds.length) throw new Error('M3 footprint not found');
const ref={libraryUuid:sys,uuid:ds[0].uuid};
const old=(await eda.pcb_PrimitiveComponent.getAll()).filter(c=>c.designator&&c.designator.indexOf('SCREW')===0);
for(const c of old) await eda.pcb_PrimitiveComponent.delete(c.primitiveId);
const screws=[['SCREW1',393.1141,2005.3869],['SCREW2',3700.1965,2005.3869],['SCREW3',393.1141,273.0934],['SCREW4',3700.1965,273.0934]];
let ok=0;
for(const [des,x,y] of screws){const o=await eda.pcb_PrimitiveComponent.create(ref,1,x,y,0,false);if(o){o.setState_Designator(des);await o.done();ok++;}}
return {found:ds.length,ref:ref,deleted:old.length,added:ok,total:(await eda.pcb_PrimitiveComponent.getAll()).length};
