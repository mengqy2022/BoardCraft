"""验证 PCB 画布的收敛式抓帧策略：连续变更模型后，如何强制得到「内容真的变了」的帧。

策略梯度：
  A) 切换激活图层 + zoomToAll
  B) 关闭并重开 PCB 标签页（原理图上已验证有效）
"""
import json, os, subprocess, base64, time, hashlib, sys
from PIL import Image

EV = os.path.dirname(os.path.abspath(__file__))
EVD = os.path.dirname(EV)
CLI = 'E:/Software/lceda-pro/lceda-pro.exe'
SESSION = 'f7d8d097-a01f-4663-b613-efae0fe00149'
FRAMES = os.path.join(EVD, 'gif_frames')
TMP = os.path.join(EV, '_cv')
os.makedirs(TMP, exist_ok=True)


def invoke(code=None, code_file=None, args=None, timeout=300000):
    cmd = [CLI, 'invoke', '--session', SESSION, '--timeout', str(timeout)]
    cmd += ['--code-file', code_file] if code_file else ['--code', code]
    if args is not None:
        cmd += ['--args', json.dumps(args)]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    ls = [l for l in p.stdout.splitlines() if l.startswith('{"ok"')]
    if not ls:
        raise RuntimeError((p.stdout + p.stderr)[:600])
    return json.loads(ls[-1])['value']


def grab(tab, tag):
    r = invoke(code_file=os.path.join(EVD, 'capture_tab.js'), args={'tabId': tab}, timeout=180000)
    data = base64.b64decode(r['data'] if 'data' in r else r['value']['data'])
    p = os.path.join(TMP, tag + '.png')
    open(p, 'wb').write(data)
    return hashlib.md5(data).hexdigest()[:10], data


def shake(tab):
    invoke(code="await eda.dmt_EditorControl.activateDocument('%s');"
                "try{await eda.pcb_Layer.selectLayer(1);}catch(e){}"
                "await new Promise(r=>setTimeout(r,400));"
                "await eda.dmt_EditorControl.zoomToAllPrimitives('%s');"
                "await new Promise(r=>setTimeout(r,700));return true;" % (tab, tab), timeout=120000)


def reopen(tab):
    """关闭并重开 PCB 标签页，强制重绘（原理图已验证有效）。"""
    r = invoke(code="const ok=await eda.dmt_EditorControl.closeDocument('%s');return ok;" % tab, timeout=120000)
    time.sleep(1.5)
    r2 = invoke(code="const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];"
                     "const T=await eda.dmt_EditorControl.openDocument(P.uuid);"
                     "await eda.dmt_EditorControl.activateDocument(T);"
                     "await new Promise(r=>setTimeout(r,1500));return T;", timeout=120000)
    return r2


def main():
    TAB = invoke(code_file=os.path.join(EV, 'probe_pcb_tabs.js'))['TAB']
    print('TAB =', TAB)
    # 删除前 120 条走线
    r = invoke(code="""
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const ls=await eda.pcb_PrimitiveLine.getAll();
let n=0;
for(const l of ls){ if(n>=120) break; try{await eda.pcb_PrimitiveLine.delete(l.primitiveId);n++;}catch(e){} }
await new Promise(r=>setTimeout(r,1200));
return {deleted:n, left:(await eda.pcb_PrimitiveLine.getAll()||[]).length};
""", timeout=180000)
    print('delete 120 ->', r)

    prev = None
    for i in range(6):
        shake(TAB)
        time.sleep(1.2)
        h, data = grab(TAB, 'shake%d' % i)
        changed = (h != prev) if prev else True
        print('  shake%d md5=%s changed=%s size=%d' % (i, h, changed, len(data)))
        if prev and changed:
            break
        prev = h

    print('  -> 尝试 close/reopen')
    TAB2 = reopen(TAB)
    time.sleep(1.5)
    h2, d2 = grab(TAB2, 'reopen')
    print('  reopen md5=%s size=%d  (与上一帧不同=%s)' % (h2, len(d2), h2 != prev))
    # 再删 120 条，看 reopen 后是否又能正常响应
    r = invoke(code="""
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const ls=await eda.pcb_PrimitiveLine.getAll();
let n=0;
for(const l of ls){ if(n>=120) break; try{await eda.pcb_PrimitiveLine.delete(l.primitiveId);n++;}catch(e){} }
await new Promise(r=>setTimeout(r,1200));
return {deleted:n, left:(await eda.pcb_PrimitiveLine.getAll()||[]).length};
""", timeout=180000)
    print('delete another 120 ->', r)
    h3, d3 = grab(TAB2, 'after2')
    print('  after2 md5=%s size=%d changed=%s' % (h3, len(d3), h3 != h2))


if __name__ == '__main__':
    main()
