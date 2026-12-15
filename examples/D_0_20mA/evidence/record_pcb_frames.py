"""Capture real PCB stages (placement, outline, routing) into the demo GIF frame set."""
import json, os, subprocess, base64, time

EV = os.path.dirname(os.path.abspath(__file__))
CLI = 'E:/Software/lceda-pro/lceda-pro.exe'
SESSION = '574e5039-8c17-4014-959b-6e514d93a256'
PCB = 'f2d5e55e6f71e083'
PCB_TAB = 'f2d5e55e6f71e083@18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461'
FRAMES = os.path.join(EV, 'gif_frames')


def invoke(code=None, code_file=None, args=None, timeout=180000):
    cmd = [CLI, 'invoke', '--session', SESSION, '--timeout', str(timeout)]
    if code_file:
        cmd += ['--code-file', code_file]
    else:
        cmd += ['--code', code]
    if args is not None:
        cmd += ['--args', json.dumps(args)]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    lines = [l for l in p.stdout.splitlines() if l.startswith('{"ok"')]
    if not lines:
        raise RuntimeError('no JSON: ' + (p.stdout + p.stderr)[:500])
    return json.loads(lines[-1])


def capture_pcb(name):
    # 2D preview is the reliable screenshot path for an editable PCB canvas
    r = invoke(code="return await eda.dmt_EditorControl.openPcb2DPreview('%s');" % PCB_TAB, timeout=120000)
    if not r.get('ok') or not r.get('value'):
        raise RuntimeError('preview failed: ' + str(r)[:300])
    tab = r['value']
    invoke(code="await eda.dmt_EditorControl.activateDocument('%s');return await eda.dmt_EditorControl.zoomToAllPrimitives('%s');" % (tab, tab), timeout=60000)
    time.sleep(1.5)
    im = invoke(code_file=os.path.join(EV, 'capture_tab.js'), args={'tabId': tab}, timeout=60000)
    v = im.get('value') or {}
    if not v.get('data'):
        raise RuntimeError('capture failed: ' + str(im)[:300])
    path = os.path.join(FRAMES, name + '.png')
    open(path, 'wb').write(base64.b64decode(v['data']))
    return path


manifest = json.load(open(os.path.join(FRAMES, 'manifest.json'), encoding='utf-8'))

# open and activate the PCB
invoke(code="const t=await eda.dmt_EditorControl.openDocument('%s');await eda.dmt_EditorControl.activateDocument(t);return t;" % PCB)

# 1) component placement
ncomp = invoke(code="return (await eda.pcb_PrimitiveComponent.getAll()).length;")['value']
if ncomp and ncomp >= 78:
    print('placement already done', ncomp)
else:
    r = invoke(code_file=os.path.join(EV, 'pcb_01_place.js'), timeout=300000)
    print('placement', str(r.get('value'))[:150])
manifest.append({'frame': '13_pcb_placement', 'action': 'PCB 元器件布局（78 器件）', 'file': capture_pcb('13_pcb_placement')})

# 2) netlist + correct board outline
invoke(code_file=os.path.join(EV, 'pcb_02b_netlist.js'), timeout=180000)
r = invoke(code="const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];const T=await eda.dmt_EditorControl.openDocument(P.uuid);await eda.dmt_EditorControl.activateDocument(T);const old=await eda.pcb_PrimitivePolyline.getAll();for(const x of old||[])await eda.pcb_PrimitivePolyline.delete(x.primitiveId);const poly=eda.pcb_MathPolygon.createPolygon(['R',275,155,3543.3071,1968.5039,0,0]);const o=await eda.pcb_PrimitivePolyline.create('',11,poly,10,false);if(o&&o.done)await o.done();return !!o;")
print('outline', str(r.get('value'))[:80])
manifest.append({'frame': '14_pcb_outline', 'action': '导入网表并布置板框', 'file': capture_pcb('14_pcb_outline')})

# 3) autorouting
r = invoke(code_file=os.path.join(EV, 'pcb_06_autoroute.js'), timeout=180000)
job = r['value']['jobId']
for _ in range(200):
    s = invoke(code="return await eda.pcb_Document.getAutoJobStatus('%s');" % job)
    if s['value']['state'] == 'completed':
        break
    time.sleep(0.2)
print('routing', s['value']['state'])
manifest.append({'frame': '15_pcb_routing', 'action': '极速引擎布线（181 线 / 22 孔）', 'file': capture_pcb('15_pcb_routing')})

json.dump(manifest, open(os.path.join(FRAMES, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('frames', len(manifest))
