// 原理图 <-> PCB 网表逐脚比对
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const nl=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const sch={};
for(const uid of Object.keys(nl.components)){
  const c=nl.components[uid]; const des=(c.props&&c.props.Designator)||uid;
  const pm=c.pinInfoMap||{};
  for(const pn of Object.keys(pm)){ const i=pm[pn]; const k=(i&&i.net)?i.net:''; (sch[k]=sch[k]||[]).push(des+'.'+pn); }
}
// PCB
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const PT=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(PT);
const pcb={};
const comps=await eda.pcb_PrimitiveComponent.getAll();
for(const c of comps){ const ps=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  for(const p of (ps||[])){ const k=p.net||''; (pcb[k]=pcb[k]||[]).push(c.designator+'.'+String(p.padNumber||p.number||p.pinNumber)); } }
// 归一化比较（忽略顺序）
const norm=o=>Object.keys(o).map(k=>k+'|'+o[k].slice().sort().join(',')).sort();
const a=norm(sch), b=norm(pcb);
const sa=new Set(a), sb=new Set(b);
const onlySch=a.filter(x=>!sb.has(x)), onlyPcb=b.filter(x=>!sa.has(x));
// 逐网络成员数对比
const schCnt={}; for(const k in sch) schCnt[k]=sch[k].length;
const pcbCnt={}; for(const k in pcb) pcbCnt[k]=pcb[k].length;
const nets=[...new Set([...Object.keys(schCnt),...Object.keys(pcbCnt)])].sort();
const diffs=nets.filter(k=>(schCnt[k]||0)!==(pcbCnt[k]||0));
return {schNetKeys:Object.keys(sch).length, pcbNetKeys:Object.keys(pcb).length,
  schNC:(sch['']||[]).length, pcbNC:(pcb['']||[]).length,
  onlySch, onlyPcb, memberDiffs:diffs.map(k=>({net:k,sch:schCnt[k]||0,pcb:pcbCnt[k]||0})),
  identical: onlySch.length===0 && onlyPcb.length===0 && diffs.length===0};
