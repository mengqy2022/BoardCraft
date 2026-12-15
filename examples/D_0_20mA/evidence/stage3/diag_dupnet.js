const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const drc=await eda.sch_Drc.check(true,false,true);
const det=drc.filter(d=>d.rule==='ONENETNAME').map(d=>({net:d.net, prims:(d.primitives||[]).map(p=>({id:p.primitiveId,name:p.name}))}));
// 找每个引脚上的 ATTR NET：sch_PrimitiveAttribute
const attrs=await eda.sch_PrimitiveAttribute.getAll();
const netAttrs=attrs.filter(a=>a.key==='NET');
const byParent={};
for(const a of netAttrs){ (byParent[a.parentPrimitiveId||a.parentId]=byParent[a.parentPrimitiveId||a.parentId]||[]).push(a.value); }
const dups=Object.entries(byParent).filter(([k,v])=>v.length>1);
const wires=await eda.sch_PrimitiveWire.getAll();
const wireById={}; for(const w of wires) wireById[w.primitiveId]=w;
const dupDetail=dups.map(([pid,vals])=>({pid, vals, wire:wireById[pid]?{net:wireById[pid].net,line:wireById[pid].line}:null}));
return {onenetDetails:det, netAttrCount:netAttrs.length, dupParentCount:dups.length, dupDetail:dupDetail.slice(0,14)};
