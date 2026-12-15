const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const wires=await eda.sch_PrimitiveWire.getAll();
const empty=wires.filter(w=>!w.net||w.net==='');
const ids=['8a831f75be8531fa','b60816b1eee18827','aa4d8b8c04865415','023364fe51dc2f42','27f6ab5eb098bef0','6ecea98849c9507e','87b63ca1e503a07c'];
const detail=empty.filter(w=>ids.includes(w.primitiveId)).map(w=>({id:w.primitiveId,line:w.line,net:w.net}));
const allEmpty=empty.map(w=>({id:w.primitiveId,line:w.line}));
return {emptyCount:empty.length, detail, allEmpty};
