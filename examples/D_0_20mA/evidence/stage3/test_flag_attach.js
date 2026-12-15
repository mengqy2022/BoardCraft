const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const cs=await eda.sch_PrimitiveComponent.getAll();
// C7.2 @ (445,630) ; 附近 +3V3 符号锚点
const wires=await eda.sch_PrimitiveWire.getAll();
const hits=wires.filter(w=>{const L=w.line||[];for(let i=0;i<L.length;i+=2){if(Math.abs(L[i]-445)<0.01&&Math.abs(L[i+1]-630)<0.01)return true;}return false;});
const out=hits.map(w=>({id:w.primitiveId,net:w.net,line:w.line}));
// 找 +3V3 符号
const flags=cs.filter(c=>c.componentType==='netflag'&&c.name==='+3V3').map(f=>({id:f.primitiveId,x:f.x,y:f.y}));
return {hits:out, plus3v3flags:flags};
