const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const out={};
const kinds=['sch_PrimitiveRectangle','sch_PrimitivePolygon','sch_PrimitivePolyline','sch_PrimitiveNetLabel','sch_PrimitiveNetPort','sch_PrimitiveText','sch_PrimitiveNote','sch_PrimitiveArc','sch_PrimitiveComponent','sch_PrimitiveWire','sch_PrimitiveJunction','sch_PrimitiveNetFlag','sch_PrimitiveBus'];
for(const k of kinds){ try{ const a=await eda[k].getAll(); out[k]=Array.isArray(a)?a.length:('ERR'); }catch(e){ out[k]='NA'; } }
// 查可能的图元类
try{ const all=await eda.sch_Primitive.getAll ? await eda.sch_Primitive.getAll() : null; out['_sch_Primitive']=all?all.length:'NA'; }catch(e){ out['_sch_Primitive']='NA'; }
return out;
