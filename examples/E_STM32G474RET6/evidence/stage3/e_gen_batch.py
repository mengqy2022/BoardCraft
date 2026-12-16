"""生成内嵌数据的 JS：分批创建铜层 / 全量还原（避免 --args 命令行 32KB 限制）。"""
import json, os

HEAD = """
const _pcbs=await eda.dmt_Pcb.getAllPcbsInfo();
const P=_pcbs.find(p=>p.name==='PCB2')||_pcbs[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,700));
const LINES=__LINES__;
const VIAS=__VIAS__;
const POURS=__POURS__;
const st={lineOk:0,lineFail:0,viaOk:0,viaFail:0,pourOk:0,pourFail:0,err:[]};
for(const l of LINES){
  try{ const o=await eda.pcb_PrimitiveLine.create(l.net,l.layer,l.startX,l.startY,l.endX,l.endY,l.lineWidth,false);
       if(o) st.lineOk++; else st.lineFail++; }
  catch(e){ st.lineFail++; if(st.err.length<10) st.err.push('L '+l.net+' '+String(e).slice(0,80)); }
}
for(const v of VIAS){
  try{ const o=await eda.pcb_PrimitiveVia.create(v.net,v.x,v.y,v.holeDiameter,v.diameter,
        v.viaType==null?0:v.viaType, v.designRuleBlindViaName||null, v.solderMaskExpansion||null, false);
       if(o) st.viaOk++; else st.viaFail++; }
  catch(e){ st.viaFail++; if(st.err.length<10) st.err.push('V '+v.net+' '+String(e).slice(0,80)); }
}
for(const p of POURS){
  try{
    const poly=eda.pcb_MathPolygon.createPolygon(p.complexPolygon.polygon);
    const o=await eda.pcb_PrimitivePour.create(p.net,p.layer,poly,p.pourFillMethod||'solid',
              !!p.preserveSilos,p.pourName,p.pourPriority,p.lineWidth,false);
    if(o){ if(o.done) await o.done(); st.pourOk++; } else st.pourFail++;
  }catch(e){ st.pourFail++; if(st.err.length<10) st.err.push('P '+String(e).slice(0,80)); }
}
__REBUILD__
await new Promise(r=>setTimeout(r,700));
const left={lines:(await eda.pcb_PrimitiveLine.getAll()||[]).length,
            vias:(await eda.pcb_PrimitiveVia.getAll()||[]).length,
            pours:(await eda.pcb_PrimitivePour.getAll()||[]).length,
            comps:(await eda.pcb_PrimitiveComponent.getAll()||[]).length};
return {st,left};
"""


def slim_line(l):
    return {k: l[k] for k in ('net', 'layer', 'startX', 'startY', 'endX', 'endY', 'lineWidth')}


def slim_via(v):
    return {k: v.get(k) for k in ('net', 'x', 'y', 'holeDiameter', 'diameter', 'viaType',
                                  'designRuleBlindViaName', 'solderMaskExpansion')}


def slim_pour(p):
    return {k: p.get(k) for k in ('net', 'layer', 'complexPolygon', 'pourFillMethod',
                                  'preserveSilos', 'pourName', 'pourPriority', 'lineWidth')}


def gen(path, lines, vias, pours, rebuild=False, strip_first=False):
    strip = """
for(let _r=1;_r<=8;_r++){
  for(const x of (await eda.pcb_PrimitivePour.getAll())||[]){try{await eda.pcb_PrimitivePour.delete(x.primitiveId);}catch(e){}}
  for(const x of (await eda.pcb_PrimitiveLine.getAll())||[]){try{await eda.pcb_PrimitiveLine.delete(x.primitiveId);}catch(e){}}
  for(const x of (await eda.pcb_PrimitiveVia.getAll())||[]){try{await eda.pcb_PrimitiveVia.delete(x.primitiveId);}catch(e){}}
  const _l=(await eda.pcb_PrimitiveLine.getAll()||[]).length,_v=(await eda.pcb_PrimitiveVia.getAll()||[]).length,_p=(await eda.pcb_PrimitivePour.getAll()||[]).length;
  if(_l===0&&_v===0&&_p===0) break;
  await new Promise(r=>setTimeout(r,800));
}
""" if strip_first else ''
    js = (HEAD.replace('__LINES__', json.dumps([slim_line(x) for x in lines], ensure_ascii=False, separators=(',', ':')))
              .replace('__VIAS__', json.dumps([slim_via(x) for x in vias], ensure_ascii=False, separators=(',', ':')))
              .replace('__POURS__', json.dumps([slim_pour(x) for x in pours], ensure_ascii=False, separators=(',', ':')))
              .replace('__REBUILD__', 'await eda.pcb_PrimitivePour.rebuildAllCopperRegions();\nawait eda.pcb_Document.save();' if rebuild else ''))
    # 把清场代码放在常量定义之前
    if strip_first:
        marker = 'const LINES='
        js = js.replace(marker, strip + marker, 1)
    open(path, 'w', encoding='utf-8').write(js)
    return os.path.getsize(path)
