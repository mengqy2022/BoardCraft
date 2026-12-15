"""Re-capture the current PCB state with fit-to-view after the 2D preview opens."""
import json, os, subprocess, base64, time
EV = os.path.dirname(os.path.abspath(__file__))
CLI = 'E:/Software/lceda-pro/lceda-pro.exe'
SESSION = '574e5039-8c17-4014-959b-6e514d93a256'
PCB_TAB = 'f2d5e55e6f71e083@18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461'
FRAMES = os.path.join(EV, 'gif_frames')

def invoke(code=None, code_file=None, args=None, timeout=120000):
    cmd = [CLI, 'invoke', '--session', SESSION, '--timeout', str(timeout)]
    cmd += ['--code-file', code_file] if code_file else ['--code', code]
    if args is not None: cmd += ['--args', json.dumps(args)]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    lines = [l for l in p.stdout.splitlines() if l.startswith('{"ok"')]
    if not lines: raise RuntimeError((p.stdout + p.stderr)[:300])
    return json.loads(lines[-1])

r = invoke(code="return await eda.dmt_EditorControl.openPcb2DPreview('%s');" % PCB_TAB)
tab = r['value']
z = invoke(code="await eda.dmt_EditorControl.activateDocument('%s');return await eda.dmt_EditorControl.zoomToAllPrimitives('%s');" % (tab, tab))
print('zoom', str(z.get('value'))[:150])
time.sleep(2)
im = invoke(code_file=os.path.join(EV, 'capture_tab.js'), args={'tabId': tab}, timeout=120000)
v = im.get('value') or {}
if not v.get('data'): raise RuntimeError(str(im)[:300])
for name in ('13_pcb_placement', '14_pcb_outline', '15_pcb_routing'):
    open(os.path.join(FRAMES, name + '.png'), 'wb').write(base64.b64decode(v['data']))
print('recaptured 3 PCB frames', v['size'])
