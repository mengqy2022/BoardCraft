"""Build a JS patch that restores the original net name on pins whose net was lost."""
import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
new_fn = sys.argv[1] if len(sys.argv) > 1 else 'redraw_D_netlist5.json'
txt = open(os.path.join(BASE, new_fn), encoding='utf-8', errors='replace').read()
new = json.loads([l for l in txt.splitlines() if l.startswith('{"ok"')][-1])['value']
if isinstance(new, str):
    new = json.loads(new)
old = json.load(open(os.path.join(BASE, '原理图_逐脚网表与DRC.json'), encoding='utf-8'))['netlist']['components']

def flat(components, new_style):
    out = {}
    for c in components:
        des = c['props']['Designator'] if new_style else c['designator']
        pins = c['pinInfoMap'] if new_style else c['pins']
        if isinstance(pins, dict):
            pins = list(pins.values())
        for p in pins:
            out[(des, str(p.get('pin') or p.get('number')))] = p.get('net') or ''
    return out

a = flat(old, False)
b = flat(list(new['components'].values()), True)
lost = [{'des': k[0], 'pin': k[1], 'net': v} for k, v in a.items() if v and not b.get(k)]

js = """const ID={projectId:'f7a1e9c0ffbc195c1682e2424cb9c5b5b41acc019e5ff5b6b9f7d1a9af9afd12',schematicName:'Schematic1',pageName:'P1'};
const TARGETS=%s;
const key=(x,y)=>Math.round(x*2)+','+Math.round(y*2);
const comps=await eda.sch_PrimitiveComponent.getAll();
const occupied=new Set();
for(const c of comps){const ps=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);for(const p of ps||[])occupied.add(key(p.x,p.y));}
let added=0, missing=[];
for(const t of TARGETS){
  const c=comps.find(x=>x.designator===t.des);
  if(!c){missing.push({...t,why:'component'});continue;}
  const ps=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  const p=(ps||[]).find(q=>q.pinNumber===t.pin);
  if(!p){missing.push({...t,why:'pin'});continue;}
  const dirs=[[10,0],[-10,0],[0,10],[0,-10],[20,0],[-20,0]];
  let d=dirs.find(v=>!occupied.has(key(p.x+v[0],p.y+v[1])))||[10,0];
  const r=await eda.sch_SourcePrimitiveWire.add({...ID,net:t.net,line:[p.x,p.y,p.x+d[0],p.y+d[1]]});
  if(!r.ok)missing.push({...t,why:'wire',err:r.error});else added++;
}
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000});
return {targets:TARGETS.length,added:added,missing:missing};
""" % json.dumps(lost, ensure_ascii=False)
open(os.path.join(BASE, 'fix_lost_nets.js'), 'w', encoding='utf-8').write(js)
print('lost pins', len(lost))
