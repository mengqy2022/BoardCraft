"""录制原理图分步帧：临时移除 SCH-26 功能分框 -> 录「无框成品」-> 重建分框 -> 录「功能分框」。"""
import json, os, subprocess, base64, time, sys, hashlib
from PIL import Image, ImageChops

EV = os.path.dirname(os.path.abspath(__file__))
EVD = os.path.dirname(EV)
CLI = 'E:/Software/lceda-pro/lceda-pro.exe'
SESSION = 'f7d8d097-a01f-4663-b613-efae0fe00149'
FRAMES = os.path.join(EVD, 'gif_frames')
CMP = (1000, 590)   # 比较用的统一尺寸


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


def value_of(r):
    v = r.get('value')
    if v is None and 'error' in r:
        raise RuntimeError(str(r)[:400])
    return v


def sch_tab():
    return value_of(invoke(code="""
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,900));
return TAB;
""", timeout=120000))


def grab(tab):
    r = invoke(code_file=os.path.join(EV, 'cap_sch.js'), timeout=180000)
    v = r.get('value') or {}
    if not v.get('data'):
        raise RuntimeError('no image: ' + str(r)[:300])
    return base64.b64decode(v['data'])


def diff_frac(a_bytes, b_bytes):
    a = Image.open(a_bytes if hasattr(a_bytes, 'read') else __import__('io').BytesIO(a_bytes)).convert('RGB').resize(CMP)
    b = Image.open(b_bytes if hasattr(b_bytes, 'read') else __import__('io').BytesIO(b_bytes)).convert('RGB').resize(CMP)
    d = ImageChops.difference(a, b).convert('L')
    hist = d.histogram()
    changed = sum(hist[12:])
    return changed / float(CMP[0] * CMP[1])


def capture(tab, name, label, pred=None, tries=10):
    last = None
    for i in range(tries):
        invoke(code="await eda.dmt_EditorControl.activateDocument('%s');"
                     "await eda.dmt_EditorControl.zoomToRegion('%s',{x1:0,y1:0,x2:200,y2:200});"
                     "await new Promise(r=>setTimeout(r,450));"
                     "await eda.dmt_EditorControl.zoomToAllPrimitives('%s');"
                     "await new Promise(r=>setTimeout(r,450));return true;" % (tab, tab, tab), timeout=120000)
        time.sleep(1.2)
        data = grab(tab)
        p = os.path.join(FRAMES, name + '.png')
        open(p, 'wb').write(data)
        last = (data, p)
        if pred is None or pred(data):
            im = Image.open(p)
            print('  saved %-18s %7d B  try=%-2d  %s' % (name, os.path.getsize(p), i + 1, label))
            return data
        time.sleep(0.8)
    data, p = last
    print('  WARN %-18s %7d B  (未收敛)  %s' % (name, os.path.getsize(p), label))
    return data


def main():
    tab = sch_tab()
    print('SCH TAB =', tab)

    print('== 1. 读取当前功能分框数量 ==')
    r = value_of(invoke(code="""
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const rects=await eda.sch_PrimitiveRectangle.getAll();
const drc=await eda.sch_Drc.check(true,false,true);
return {rects:(rects||[]).length, drcGroups:(Array.isArray(drc)?drc.length:null)};
""", timeout=180000))
    print('   ', json.dumps(r, ensure_ascii=False))

    print('== 2. 临时移除功能分框 -> 录制「无框成品」帧 ==')
    r = value_of(invoke(code="""
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
let n=0;
for(const r of (await eda.sch_PrimitiveRectangle.getAll())||[]){ try{await eda.sch_PrimitiveRectangle.delete(r.primitiveId);n++;}catch(e){} }
await new Promise(r=>setTimeout(r,1500));
return {deleted:n, now:(await eda.sch_PrimitiveRectangle.getAll()||[]).length};
""", timeout=180000))
    print('   ', json.dumps(r, ensure_ascii=False))
    d_nobox = capture(tab, '12_final', '连线/网络/电源符号完成（SCH-26 分框前）')

    print('== 3. 重建 SCH-26 功能分框（14 个模块框）-> 录制「功能分框」帧 ==')
    r = value_of(invoke(code_file=os.path.join(EV, 'draw_frames.js'), timeout=240000))
    print('   created:', len(r.get('created') or []), 'rects now:', r.get('rects'),
          'drcGroups:', r.get('drcGroups'))
    if r.get('rects') != 14:
        raise RuntimeError('功能分框重建失败：rects=%s' % r.get('rects'))
    d_box = capture(tab, '13_sch_frames', 'SCH-26 功能分框（14 个模块框）',
                    pred=lambda d: diff_frac(d_nobox, d) > 0.002)

    print('== 4. 校验原理图状态 ==')
    r = value_of(invoke(code_file=os.path.join(EV, 'verify_sch2.js'), timeout=240000))
    print('   ', json.dumps(r, ensure_ascii=False))
    print('   无框帧 vs 分框帧 像素差异 = %.4f' % diff_frac(d_nobox, d_box))
    return 0


if __name__ == '__main__':
    sys.exit(main())
