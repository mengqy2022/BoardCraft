"""生成例子D的 PCB 铜层重建脚本（使用按成员推导的新网名映射）。"""
import json,sys
sys.stdout.reconfigure(encoding='utf-8')
B='D:/workplace/workplace_Embedded/contest/BoardCraft/examples/D_0_20mA/evidence/'
NM=json.load(open(B+'stage3/net_map2.json',encoding='utf-8'))
netmap=NM['netmap']; padmap=NM['padmap']
CU=json.load(open(B+'stage3/orig_copper.json',encoding='utf-8'))

def mp(n):
    return netmap.get(n,n)

lines=[]
for l in CU['lines']:
    lines.append({'net':mp(l['net']),'layer':l['layer'],'x1':l['x1'],'y1':l['y1'],
                  'x2':l['x2'],'y2':l['y2'],'w':l.get('w',10)})
vias=[]
for v in CU['vias']:
    vias.append({'net':mp(v['net']),'x':v['x'],'y':v['y'],'h':v['h'],'d':v['d']})

# 焊盘网名：原工程原理图网表 -> 我方网名；NC 引脚置空
orig=json.load(open(B+'网表_JLCEDA.json',encoding='utf-8'))
padassign={}
for uid,c in orig['components'].items():
    des=(c.get('props') or {}).get('Designator') or uid
    for pn,info in (c.get('pinInfoMap') or {}).items():
        on=(info or {}).get('net') or ''
        if on=='': padassign[des+'.'+pn]=''
        else: padassign[des+'.'+pn]=netmap.get(on,on)

POURS=[{"net":"GND","layer":1,"poly":["R",240,2180,3670,2100,0,0],"name":"POUR1","lw":0.2},
       {"net":"GND","layer":2,"poly":["R",230,2185,3645,2090,0,0],"name":"POUR2","lw":0.2}]

js = '''// 例子D PCB 铜层重建（按新网名映射；由 make_rebuild2.py 生成）
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);

// 0) 焊盘赋网（与原理图网表一致）
const PADNETS=%s;
const comps=await eda.pcb_PrimitiveComponent.getAll();
let padOK=0,padFail=[];
for(const c of comps){
  const ps=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  for(const p of (ps||[])){
    const key=c.designator+'.'+String(p.padNumber||p.number||p.pinNumber);
    if(!(key in PADNETS)) continue;
    const want=PADNETS[key];
    if((p.net||'')===want) { padOK++; continue; }
    try{ await eda.pcb_PrimitivePad.modify(p.primitiveId,{net:want}); padOK++; }
    catch(e){ padFail.push(key+':'+String(e).slice(0,60)); }
  }
}
await new Promise(r=>setTimeout(r,800));

// 1) 清空旧铜层
const oldL=await eda.pcb_PrimitiveLine.getAll();
const oldV=await eda.pcb_PrimitiveVia.getAll();
const oldP=await eda.pcb_PrimitivePour.getAll();
const oldPo=await eda.pcb_PrimitivePoured.getAll();
for(const p of (oldP||[])){try{await eda.pcb_PrimitivePour.delete(p.primitiveId);}catch(e){}}
for(const x of (oldL||[])){try{await eda.pcb_PrimitiveLine.delete(x.primitiveId);}catch(e){}}
for(const x of (oldV||[])){try{await eda.pcb_PrimitiveVia.delete(x.primitiveId);}catch(e){}}
for(const x of (oldPo||[])){try{await eda.pcb_PrimitivePoured.delete(x.primitiveId);}catch(e){}}
await new Promise(r=>setTimeout(r,1500));

// 2) 铺铜
const POURS=%s;
let pok=0,pfail=[];
for(const p of POURS){
  try{
    const poly=eda.pcb_MathPolygon.createPolygon(p.poly);
    const o=await eda.pcb_PrimitivePour.create(p.net,p.layer,poly,'solid',false,p.name||'POUR',0,p.lw||10,false);
    if(o){ if(o.done) await o.done(); pok++; } else pfail.push('null:'+p.net);
  }catch(e){ pfail.push(p.net+':'+String(e).slice(0,70)); }
}

// 3) 过孔
const VIAS=%s;
let vok=0,vfail=[];
for(const v of VIAS){
  try{ const o=await eda.pcb_PrimitiveVia.create(v.net,v.x,v.y,v.h,v.d,0,null,null,false); if(o)vok++; else vfail.push('null'); }
  catch(e){ vfail.push(v.net+':'+String(e).slice(0,70)); }
}

// 4) 走线
const LINES=%s;
let lok=0,lfail=[];
for(const l of LINES){
  try{ const o=await eda.pcb_PrimitiveLine.create(l.net,l.layer,l.x1,l.y1,l.x2,l.y2,l.w,false); if(o)lok++; else lfail.push('null:'+l.net); }
  catch(e){ lfail.push(l.net+':'+String(e).slice(0,70)); }
}
try{ await eda.pcb_PrimitivePour.rebuildAllCopperRegions(); }catch(e){}
await new Promise(r=>setTimeout(r,2000));

// 5) DRC
const drc=await eda.pcb_Drc.check(true,false,true);
const rules={};
for(const d of drc) rules[d.name||d.rule]=(rules[d.name||d.rule]||0)+1;
const comps2=await eda.pcb_PrimitiveComponent.getAll();
const pads=[];
for(const c of comps2){
  const ps=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  for(const p of (ps||[])) pads.push(c.designator+'.'+String(p.padNumber||p.number)+'='+(p.net||'-'));
}
return {pads:{ok:padOK,fail:padFail.slice(0,8)}, pours:{req:POURS.length,ok:pok,fail:pfail.slice(0,5)},
  vias:{req:VIAS.length,ok:vok,fail:vfail.slice(0,5)},
  lines:{req:LINES.length,ok:lok,fail:lfail.slice(0,5)},
  now:{lines:(await eda.pcb_PrimitiveLine.getAll()).length,vias:(await eda.pcb_PrimitiveVia.getAll()).length,
       pours:(await eda.pcb_PrimitivePour.getAll()).length,poured:(await eda.pcb_PrimitivePoured.getAll()).length},
  drcCount:drc.length, drcRules:rules,
  drcDetail:drc.map(d=>JSON.stringify(d).slice(0,300)),
  padNets:pads};
''' % (json.dumps(padassign,ensure_ascii=False),
       json.dumps(POURS,ensure_ascii=False),
       json.dumps(vias,ensure_ascii=False),
       json.dumps(lines,ensure_ascii=False))

open(B+'stage3/rebuild_copper2.js','w',encoding='utf-8').write(js)
print('生成 rebuild_copper2.js  大小=%d 字节'%len(js))
print('走线 %d  过孔 %d  焊盘赋网 %d'%(len(lines),len(vias),len(padassign)))
import collections
print('铜层网名分布:',collections.Counter(l['net'] for l in lines).most_common(8))
