"""测试：什么操作能强制画布重绘（删除图元后 getCurrentRenderedAreaImage 仍返回旧位图）。"""
import json, os, subprocess, base64, time, sys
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


def shot(tab, name, trigger):
    if trigger == 'zoomregion':
        code = ("await eda.dmt_EditorControl.activateDocument('%s');"
                "await eda.dmt_EditorControl.zoomToRegion('%s',{x1:0,y1:0,x2:120,y2:120});"
                "await new Promise(r=>setTimeout(r,600));"
                "await eda.dmt_EditorControl.zoomToAllPrimitives('%s');return true;" % (tab, tab, tab))
    elif trigger == 'switch':
        code = ("const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];"
                "const ST=await eda.dmt_EditorControl.openDocument(S.uuid);"
                "await eda.dmt_EditorControl.activateDocument(ST);"
                "await new Promise(r=>setTimeout(r,900));"
                "await eda.dmt_EditorControl.activateDocument('%s');"
                "await new Promise(r=>setTimeout(r,900));"
                "await eda.dmt_EditorControl.zoomToAllPrimitives('%s');return true;" % (tab, tab))
    else:
        code = ("await eda.dmt_EditorControl.activateDocument('%s');"
                "await eda.dmt_EditorControl.zoomToAllPrimitives('%s');return true;" % (tab, tab))
    invoke(code=code, timeout=120000)
    time.sleep(1.2)
    r = invoke(code_file=os.path.join(EVD, 'capture_tab.js'), args={'tabId': tab}, timeout=180000)
    v = r.get('value') or {}
    p = os.path.join(FRAMES, name + '.png')
    open(p, 'wb').write(base64.b64decode(v['data']))
    im = Image.open(p)
    im.crop((30, 24, im.size[0], im.size[1])).save(p)
    print('  %-26s %8d bytes  trigger=%s' % (name, os.path.getsize(p), trigger))
    return p


if __name__ == '__main__':
    t = invoke(code_file=os.path.join(EV, 'probe_pcb_tabs.js'))['value']
    TAB = t['TAB']
    print('删除全部铜层 + 板框 ...')
    r = invoke(code_file=os.path.join(EV, 'strip_all.js'), args={'keepOutline': False})['value']
    print('  left:', json.dumps(r['left'], ensure_ascii=False))
    for trig in ('plain', 'zoomregion', 'switch'):
        shot(TAB, '_repaint_' + trig, trig)
