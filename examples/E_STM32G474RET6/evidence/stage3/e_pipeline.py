"""例子 E 分步 GIF 抓帧管线的公共工具（复用例子 D 的收敛式抓帧结论）。

关键结论（例子 D 实测）：编辑器 TAB 的画布位图在 CLI 驱动下对缩放抖动 /
切换激活图层完全无响应；唯一能强制重绘的手段是关闭并重新打开该 PCB 标签页。
因此每帧流程：save -> closeDocument -> openDocument -> zoomToAllPrimitives
-> getCurrentRenderedAreaImage -> 校验帧指纹与上一帧不同。
"""
import json, os, subprocess, base64, time, hashlib
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
EV = os.path.dirname(HERE)
CLI = 'E:/Software/lceda-pro/lceda-pro.exe'
SESSION = 'e5fe2407-d349-4d8b-9c3c-9df7f61dbd3a'
FRAMES = os.path.join(EV, 'gif_frames')
CAPTURE_JS = os.path.join(EV, '..', '..', 'D_0_20mA', 'evidence', 'capture_tab.js')
CAPTURE_JS = os.path.abspath(CAPTURE_JS)
# 本工程有两个 Board：Board1/PCB1 为空板，实际成品在 Board2/PCB2
PCB_PICK = "const _pcbs=await eda.dmt_Pcb.getAllPcbsInfo();const P=_pcbs.find(p=>p.name==='PCB2')||_pcbs[0];"


def invoke(code=None, code_file=None, args=None, timeout=300000):
    cmd = [CLI, 'invoke', '--session', SESSION, '--timeout', str(timeout)]
    cmd += ['--code-file', code_file] if code_file else ['--code', code]
    if args is not None:
        cmd += ['--args', json.dumps(args, ensure_ascii=False)]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    ls = [l for l in p.stdout.splitlines() if l.startswith('{"ok"')]
    if not ls:
        raise RuntimeError((p.stdout + p.stderr)[:1200])
    obj = json.loads(ls[-1])
    if not obj.get('ok'):
        raise RuntimeError(json.dumps(obj, ensure_ascii=False)[:1200])
    return obj['value']


def save_pcb():
    return invoke(code=PCB_PICK + "const T=await eda.dmt_EditorControl.openDocument(P.uuid);"
                       "await eda.dmt_EditorControl.activateDocument(T);"
                       "await new Promise(r=>setTimeout(r,500));"
                       "const s=await eda.pcb_Document.save();"
                       "await new Promise(r=>setTimeout(r,1200));return String(s);", timeout=180000)


def reopen_pcb(tab):
    try:
        invoke(code="await eda.dmt_EditorControl.closeDocument('%s');return true;" % tab, timeout=120000)
    except Exception:
        pass
    time.sleep(1.2)
    return invoke(code=PCB_PICK + "const T=await eda.dmt_EditorControl.openDocument(P.uuid);"
                       "await eda.dmt_EditorControl.activateDocument(T);"
                       "await new Promise(r=>setTimeout(r,1500));return T;", timeout=120000)


def capture(tab, name, label, bounds, out_wh=(1400, 900), prev_md5=None, tries=5):
    """保存 -> 重开标签页 -> zoomAll -> 抓帧，直到指纹与上一帧不同。返回 (新tab, md5)。"""
    OUT_W, OUT_H = out_wh
    B_X1, B_X2, B_Y1, B_Y2 = bounds
    data, md5, view = None, None, None
    for i in range(tries):
        save_pcb()
        tab = reopen_pcb(tab)
        view = invoke(code="await eda.dmt_EditorControl.activateDocument('%s');"
                           "const b=await eda.dmt_EditorControl.zoomToAllPrimitives('%s');"
                           "await new Promise(r=>setTimeout(r,700));"
                           "return JSON.parse(JSON.stringify(b));" % (tab, tab), timeout=120000)
        time.sleep(1.1)
        r = invoke(code_file=CAPTURE_JS, args={'tabId': tab}, timeout=180000)
        data = base64.b64decode(r['data'] if 'data' in r else r['value']['data'])
        md5 = hashlib.md5(data).hexdigest()
        if prev_md5 is None or md5 != prev_md5:
            break
        print('      (重试 %d：画面未更新)' % (i + 1))
        time.sleep(0.8)

    tmp = os.path.join(HERE, '_e_proc_tmp.png')
    open(tmp, 'wb').write(data)
    im = Image.open(tmp).convert('RGB')
    W, H = im.size
    sx = W / float(view['right'] - view['left'])
    sy = H / float(view['top'] - view['bottom'])
    px0 = max(0, int((B_X1 - view['left']) * sx) - 12)
    px1 = min(W, int((B_X2 - view['left']) * sx) + 12)
    py0 = max(0, int((view['top'] - B_Y2) * sy) - 12)
    py1 = min(H, int((view['top'] - B_Y1) * sy) + 12)
    im = im.crop((px0, py0, px1, py1)).resize((OUT_W, OUT_H), Image.LANCZOS)
    p = os.path.join(FRAMES, name + '.png')
    im.save(p)
    print('    saved %-24s %8d B  md5=%s  %s' % (name, os.path.getsize(p), md5[:10], label))
    return tab, md5
