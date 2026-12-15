// 原理图取景：全选图元 -> 缩放到选中 -> 返回可视边界
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,900));
const ids=[];
const push=async (arr)=>{ for(const o of (arr||[])){ const id=o.primitiveId||(o.getState_PrimitiveId&&o.getState_PrimitiveId()); if(id) ids.push(id); } };
await push(await eda.sch_PrimitiveComponent.getAll());
await push(await eda.sch_PrimitiveWire.getAll());
await push(await eda.sch_PrimitiveText.getAll());
await push(await eda.sch_PrimitiveRectangle.getAll());
const sel=await eda.sch_SelectControl.doSelectPrimitives(ids);
await new Promise(r=>setTimeout(r,500));
const bounds=await eda.dmt_EditorControl.zoomToSelectedPrimitives(TAB);
await new Promise(r=>setTimeout(r,400));
const selN=(await eda.sch_SelectControl.getAllSelectedPrimitives_PrimitiveId()||[]).length;
await eda.sch_SelectControl.clearSelected();
return {n:ids.length, sel:sel, selN:selN, bounds:JSON.parse(JSON.stringify(bounds))};
