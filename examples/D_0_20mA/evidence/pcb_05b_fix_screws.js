const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const all=await eda.pcb_PrimitiveComponent.getAll();
const donor=all.find(c=>c.designator==='C2');
if(!donor) throw new Error('donor C2 missing');
const ref={libraryUuid:donor.component.libraryUuid,uuid:donor.component.uuid&&donor.component.uuid.uuid?donor.component.uuid.uuid:donor.component.uuid};
const old=all.filter(c=>c.designator&&c.designator.indexOf('SCREW')===0);
for(const c of old) await eda.pcb_PrimitiveComponent.delete(c.primitiveId);
const screws=[['SCREW1',393.1141,2005.3869],['SCREW2',3700.1965,2005.3869],['SCREW3',393.1141,273.0934],['SCREW4',3700.1965,273.0934]];
let ok=0;
for(const [des,x,y] of screws){const o=await eda.pcb_PrimitiveComponent.create(ref,1,x,y,0,false);if(o){o.setState_Designator(des);await o.done();ok++;}}
return {ref:ref,deleted:old.length,added:ok,total:(await eda.pcb_PrimitiveComponent.getAll()).length};
