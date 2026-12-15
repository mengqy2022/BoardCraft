"""重录 PCB 分步帧：用图层可见性制造真实递进（不删除任何图元）。"""
import json, os, subprocess, base64, time, sys

EV = os.path.dirname(os.path.abspath(__file__))
CLI = 'E:/Software/lceda-pro/lceda-pro.exe'
SESSION = 'f7d8d097-a01f-4663-b613-efae0fe00149'
FRAMES = os.path.join(os.path.dirname(EV), 'gif_frames')
PROBE = os.path.join(EV, 'probe_pcb_tabs.js')


def invoke(code=None, code_file=None, args=None, timeout=180000):
    cmd = [CLI, 'invoke', '--session', SESSION, '--timeout', str(timeout)]
    cmd += ['--code-file', code_file] if code_file else ['--code', code]
    if args is not None:
        cmd += ['--args', json.dumps(args)]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    lines = [l for l in p.stdout.splitlines() if l.startswith('{"ok"')]
    if not lines:
        raise RuntimeError((p.stdout + p.stderr)[:400])
    return json.loads(lines[-1])


def get_tabs():
    r = invoke(code_file=PROBE)
    return r['value']


def set_layers(visible, invisible):
    r = invoke(code_file=os.path.join(EV, 'layer_ctl.js'),
               args={'visible': visible, 'invisible': invisible}, timeout=120000)
    return r.get('value')


def capture(tab, name, label=''):
    invoke(code="await eda.dmt_EditorControl.activateDocument('%s');await eda.dmt_EditorControl.zoomToAllPrimitives('%s');return true;" % (tab, tab))
    time.sleep(1.0)
    r = invoke(code_file=os.path.join(os.path.dirname(EV), 'capture_tab.js'),
               args={'tabId': tab}, timeout=120000)
    v = r.get('value') or {}
    if not v.get('data'):
        raise RuntimeError('no image: ' + str(r)[:300])
    p = os.path.join(FRAMES, name + '.png')
    open(p, 'wb').write(base64.b64decode(v['data']))
    print('  saved %-22s %8d bytes  %s' % (name, os.path.getsize(p), label))
    return p


if __name__ == '__main__':
    t = get_tabs()
    print('TAB   =', t['TAB'])
    print('PREV  =', t['previewTab'])
