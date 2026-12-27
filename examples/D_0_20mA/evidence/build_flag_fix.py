"""Generate JS that moves net flags off pin anchors and reconnects them with a short wire."""
import json, os
BASE = os.path.dirname(os.path.abspath(__file__))
import sys, os
sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../tools')))
from d_readonly_source import require
v = json.load(open(str(require('raw_source_sch_primitives.json')), encoding='utf-8'))['value']
pts = []
for w in v['wires']:
    l = w.get('line') or []
    if len(l) >= 4 and l[0] == l[2] and l[1] == l[3]:
        pts.append([round(l[0], 3), round(l[1], 3)])

js = """const ID={projectId:'f7a1e9c0ffbc195c1682e2424cb9c5b5b41acc019e5ff5b6b9f7d1a9af9afd12',schematicName:'Schematic1',pageName:'P1'};
const PTS=%s;
const ids=await eda.sch_PrimitiveComponent.getAllPrimitiveId('netflag');
const found=[];
for(const id of ids){const c=await eda.sch_PrimitiveComponent.get(id);if(c)found.push({id:id,x:c.x,y:c.y,net:c.net,rotation:c.rotation,mirror:c.mirror});}
let moved=0, wired=0, skipped=0;
for(const p of PTS){
  const f=found.find(q=>Math.abs(q.x-p[0])<0.6&&Math.abs(q.y-p[1])<0.6);
  if(!f){skipped++;continue;}
  const nx=p[0]+10, ny=p[1];
  const rm=await eda.sch_SourcePrimitiveComponent.remove({...ID,primitiveId:f.id});
  if(!rm.ok) throw new Error('remove failed '+JSON.stringify(f));
  const type=(f.net==='GND')?'Ground':'Power';
  const add=await eda.sch_SourcePrimitiveComponent.addNetFlag({...ID,type:type,net:f.net||'',x:nx,y:ny,rotation:f.rotation,mirror:f.mirror});
  if(!add.ok) throw new Error('add failed '+JSON.stringify(f)+JSON.stringify(add));
  const w=await eda.sch_SourcePrimitiveWire.add({...ID,net:f.net||'',line:[p[0],p[1],nx,ny]});
  if(!w.ok) throw new Error('wire failed '+JSON.stringify(f)+JSON.stringify(w));
  moved++;wired++;
}
await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000});
return {points:PTS.length,moved:moved,wired:wired,skipped:skipped,flags:(await eda.sch_PrimitiveComponent.getAllPrimitiveId('netflag')).length};
""" % json.dumps(pts, ensure_ascii=False)
open(os.path.join(BASE, 'fix_all_flags.js'), 'w', encoding='utf-8').write(js)
print('points', len(pts))
