"""Rebuild the PCB demo states in order and capture each with the editable canvas."""
import json, os, subprocess, base64, time
EV = os.path.dirname(os.path.abspath(__file__))
CLI = 'E:/Software/lceda-pro/lceda-pro.exe'
SESSION = '574e5039-8c17-4014-959b-6e514d93a256'
TAB = 'f2d5e55e6f71e083@18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461'
FRAMES = os.path.join(EV, 'gif_frames')

def invoke(code=None, code_file=None, args=None, timeout=180000):
    cmd = [CLI, 'invoke', '--session', SESSION, '--timeout', str(timeout)]
    cmd += ['--code-file', code_file] if code_file else ['--code', code]
    if args is not None: cmd += ['--args', json.dumps(args)]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    lines = [l for l in p.stdout.splitlines() if l.startswith('{"ok"')]
    if not lines: raise RuntimeError((p.stdout + p.stderr)[:300])
    return json.loads(lines[-1])

def cap(name):
    invoke(code="await eda.dmt_EditorControl.activateDocument('%s');return await eda.dmt_EditorControl.zoomToAllPrimitives('%s');" % (TAB, TAB))
    time.sleep(0.6)
    r = invoke(code_file=os.path.join(EV, 'capture_tab.js'), args={'tabId': TAB}, timeout=60000)
    v = r.get('value') or {}
    if not v.get('data'): raise RuntimeError(str(r)[:300])
    open(os.path.join(FRAMES, name + '.png'), 'wb').write(base64.b64decode(v['data']))
    print(name, v['size'])

# clear all copper and outline back to placement-only state
invoke(code="""
await eda.dmt_EditorControl.activateDocument('%s');
for(const [fn,get] of [['pcb_PrimitiveLine','pcb_PrimitiveLine'],['pcb_PrimitiveVia','pcb_PrimitiveVia'],['pcb_PrimitivePour','pcb_PrimitivePour'],['pcb_PrimitivePolyline','pcb_PrimitivePolyline']]){
 const arr=await eda[get].getAll();for(const o of arr||[])await eda[fn].delete(o.primitiveId);
}
return true;
""" % TAB, timeout=300000)
cap('13_pcb_placement')

# board outline
invoke(code="""
await eda.dmt_EditorControl.activateDocument('%s');
const poly=eda.pcb_MathPolygon.createPolygon(['R',275,155,3543.3071,1968.5039,0,0]);
const o=await eda.pcb_PrimitivePolyline.create('',11,poly,10,false);if(o&&o.done)await o.done();return !!o;
""" % TAB)
cap('14_pcb_outline')

# autoroute
r = invoke(code_file=os.path.join(EV, 'pcb_06_autoroute.js'), timeout=180000)
job = r['value']['jobId']
for _ in range(200):
    s = invoke(code="return await eda.pcb_Document.getAutoJobStatus('%s');" % job)
    if s['value']['state'] == 'completed': break
    time.sleep(0.2)
print('routing', s['value']['state'])
cap('15_pcb_routing')
