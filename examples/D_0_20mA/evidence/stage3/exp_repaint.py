"""聚焦实验：清空铜层后，用不同触发序列强制画布重绘，找出可靠方案。"""
import json, os, subprocess, base64, time, hashlib
from PIL import Image

EV = os.path.dirname(os.path.abspath(__file__))
EVD = os.path.dirname(EV)
CLI = 'E:/Software/lceda-pro/lceda-pro.exe'
SESSION = 'f7d8d097-a01f-4663-b613-efae0fe00149'
FRAMES = os.path.join(EVD, 'gif_frames')


def invoke(code=None, code_file=None, args=None, timeout=300000):
    cmd = [CLI, 'invoke', '--session', SESSION, '--timeout', str(timeout)]
    cmd += ['--code-file', code_file] if code_file else ['--code', code]
    if args is not None:
        cmd += ['--args', json.dumps(args)]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    lines = [l for l in p.stdout.splitlines() if l.startswith('{"ok"')]
    if not lines:
        raise RuntimeError((p.stdout + p.stderr)[:500])
    return json.loads(lines[-1])


def state():
    r = invoke(code="""
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
return {lines:(await eda.pcb_PrimitiveLine.getAll()||[]).length,
        vias:(await eda.pcb_PrimitiveVia.getAll()||[]).length,
        pours:(await eda.pcb_PrimitivePour.getAll()||[]).length,
        polys:(await eda.pcb_PrimitivePolyline.getAll()||[]).length};
""", timeout=120000)
    return r['value']


def grab(tab, name):
    r = invoke(code_file=os.path.join(EVD, 'capture_tab.js'), args={'tabId': tab}, timeout=180000)
    v = r.get('value') or {}
    p = os.path.join(FRAMES, name + '.png')
    open(p, 'wb').write(base64.b64decode(v['data']))
    im = Image.open(p)
    im.crop((30, 24, im.size[0], im.size[1])).save(p)
    d = open(p, 'rb').read()
    return name, len(d), hashlib.md5(d).hexdigest()[:10]


T = invoke(code_file=os.path.join(EV, 'probe_pcb_tabs.js'))['value']
TAB = T['TAB']

print('清空铜层 ...')
r = invoke(code_file=os.path.join(EV, 'strip_all.js'), args={'keepOutline': False})['value']
print('  left:', json.dumps(r['left'], ensure_ascii=False))

print('model state after strip:', json.dumps(state(), ensure_ascii=False))

# A: zoomToRegion -> zoomToAll
invoke(code="await eda.dmt_EditorControl.activateDocument('%s');"
            "await eda.dmt_EditorControl.zoomToRegion('%s',{x1:0,y1:0,x2:120,y2:120});"
            "await new Promise(r=>setTimeout(r,800));"
            "await eda.dmt_EditorControl.zoomToAllPrimitives('%s');return true;" % (TAB, TAB, TAB), timeout=120000)
time.sleep(2.0)
print('A zoomregion       ', grab(TAB, '_exp_A'))

# B: 切到原理图再切回 + zoom
invoke(code="const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];"
            "const ST=await eda.dmt_EditorControl.openDocument(S.uuid);"
            "await eda.dmt_EditorControl.activateDocument(ST);await new Promise(r=>setTimeout(r,1200));"
            "await eda.dmt_EditorControl.activateDocument('%s');await new Promise(r=>setTimeout(r,1200));"
            "await eda.dmt_EditorControl.zoomToAllPrimitives('%s');return true;" % (TAB, TAB), timeout=120000)
time.sleep(2.0)
print('B switch           ', grab(TAB, '_exp_B'))

# C: 两轮 zoom 循环
invoke(code="await eda.dmt_EditorControl.activateDocument('%s');"
            "for(let i=0;i<3;i++){"
            "await eda.dmt_EditorControl.zoomToRegion('%s',{x1:0,y1:0,x2:100+i*50,y2:100+i*50});"
            "await new Promise(r=>setTimeout(r,500));"
            "await eda.dmt_EditorControl.zoomToAllPrimitives('%s');"
            "await new Promise(r=>setTimeout(r,500));}return true;" % (TAB, TAB, TAB), timeout=120000)
time.sleep(2.0)
print('C multi-zoom       ', grab(TAB, '_exp_C'))

# D: 预览 tab（3d- 前缀）
PREV = invoke(code_file=os.path.join(EV, 'probe_pcb_tabs.js'))['value']['previewTab']
invoke(code="await eda.dmt_EditorControl.activateDocument('%s');"
            "await eda.dmt_EditorControl.zoomToRegion('%s',{x1:0,y1:0,x2:120,y2:120});"
            "await new Promise(r=>setTimeout(r,800));"
            "await eda.dmt_EditorControl.zoomToAllPrimitives('%s');return true;" % (PREV, PREV, PREV), timeout=120000)
time.sleep(2.0)
print('D preview-tab      ', grab(PREV, '_exp_D'))

print('model state now    ', json.dumps(state(), ensure_ascii=False))
