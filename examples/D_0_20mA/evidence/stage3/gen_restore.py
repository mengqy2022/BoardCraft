"""从 final_copper_backup.json 生成 restore_copper.js（完整还原铜层）。"""
import json, os

EV = os.path.dirname(os.path.abspath(__file__))
bk = json.load(open(os.path.join(EV, 'final_copper_backup.json'), encoding='utf-8'))

lines = bk['lines']
vias = bk['vias']
pours = [
    {'net': 'GND', 'layer': 1, 'name': 'POUR1', 'lw': 0.2,
     'poly': ['R', 240, 2180, 3670, 2100, 0, 0]},
    {'net': 'GND', 'layer': 2, 'name': 'POUR2', 'lw': 0.2,
     'poly': ['R', 230, 2185, 3645, 2090, 0, 0]},
]
outline = ['R', 275, 2123.5039, 3543.3071, 1968.5039, 0, 118.1102]

js = []
js.append("// 自动生成：从 final_copper_backup.json 完整还原 PCB 铜层")
js.append("const LINES=%s;" % json.dumps(lines))
js.append("const VIAS=%s;" % json.dumps(vias))
js.append("const POURS=%s;" % json.dumps(pours))
js.append("const OUTLINE=%s;" % json.dumps(outline))
js.append(r"""
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,900));
const st={lineOk:0,lineFail:0,viaOk:0,viaFail:0,pourOk:0,pourFail:0,outline:0,err:[]};
// 清空现有铜（保证幂等）
for(const p of (await eda.pcb_PrimitivePour.getAll())||[]) try{await eda.pcb_PrimitivePour.delete(p.primitiveId);}catch(e){}
for(const x of (await eda.pcb_PrimitivePoured.getAll())||[]) try{await eda.pcb_PrimitivePoured.delete(x.primitiveId);}catch(e){}
for(const x of (await eda.pcb_PrimitiveLine.getAll())||[]) try{await eda.pcb_PrimitiveLine.delete(x.primitiveId);}catch(e){}
for(const x of (await eda.pcb_PrimitiveVia.getAll())||[]) try{await eda.pcb_PrimitiveVia.delete(x.primitiveId);}catch(e){}
await new Promise(r=>setTimeout(r,800));
// 板框（已存在则不重复创建）
const existPolys=(await eda.pcb_PrimitivePolyline.getAll())||[];
if(existPolys.some(p=>p.layer===11)){
  st.outline='kept';
}else{
  try{
    const poly=eda.pcb_MathPolygon.createPolygon(OUTLINE);
    const o=await eda.pcb_PrimitivePolyline.create('',11,poly,10,false);
    if(o){ if(o.done) await o.done(); st.outline=1; } else st.err.push('outline null');
  }catch(e){ st.err.push('outline '+String(e).slice(0,80)); }
}
// 走线
for(const l of LINES){
  try{ const o=await eda.pcb_PrimitiveLine.create(l.net,l.layer,l.x1,l.y1,l.x2,l.y2,l.w,false); if(o) st.lineOk++; else st.lineFail++; }
  catch(e){ st.lineFail++; if(st.err.length<12) st.err.push('L '+l.net+' '+String(e).slice(0,60)); }
}
// 过孔
for(const v of VIAS){
  try{ const o=await eda.pcb_PrimitiveVia.create(v.net,v.x,v.y,v.h,v.d,v.vt==null?0:v.vt,null,null,false); if(o) st.viaOk++; else st.viaFail++; }
  catch(e){ st.viaFail++; if(st.err.length<12) st.err.push('V '+v.net+' '+String(e).slice(0,60)); }
}
// 铺铜
for(const p of POURS){
  try{
    const poly=eda.pcb_MathPolygon.createPolygon(p.poly);
    const o=await eda.pcb_PrimitivePour.create(p.net,p.layer,poly,'solid',false,p.name,0,p.lw,false);
    if(o){ if(o.done) await o.done(); st.pourOk++; } else st.pourFail++;
  }catch(e){ st.pourFail++; if(st.err.length<12) st.err.push('P '+p.net+' '+String(e).slice(0,60)); }
}
try{ await eda.pcb_PrimitivePour.rebuildAllCopperRegions(); }catch(e){ st.err.push('rebuild '+String(e).slice(0,80)); }
await new Promise(r=>setTimeout(r,2500));
const left={lines:(await eda.pcb_PrimitiveLine.getAll()||[]).length,vias:(await eda.pcb_PrimitiveVia.getAll()||[]).length,
            pours:(await eda.pcb_PrimitivePour.getAll()||[]).length,poured:(await eda.pcb_PrimitivePoured.getAll()||[]).length,
            polys:(await eda.pcb_PrimitivePolyline.getAll()||[]).length};
return {st,left};
""")

open(os.path.join(EV, 'restore_copper.js'), 'w', encoding='utf-8').write('\n'.join(js))
print('generated restore_copper.js  lines=%d vias=%d pours=%d' % (len(lines), len(vias), len(pours)))
