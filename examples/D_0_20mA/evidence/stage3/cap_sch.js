const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,1200));
try{ await eda.dmt_EditorControl.zoomToAllPrimitives(TAB); }catch(e){}
await new Promise(r=>setTimeout(r,1500));
const image = await eda.dmt_EditorControl.getCurrentRenderedAreaImage(TAB);
if(!image) return {err:'NO_IMAGE'};
const buf=await image.arrayBuffer();
let s=''; const bytes=new Uint8Array(buf);
for(let i=0;i<bytes.length;i+=8192) s+=String.fromCharCode.apply(null,bytes.subarray(i,i+8192));
return {mime:image.type,size:image.size,data:btoa(s)};
