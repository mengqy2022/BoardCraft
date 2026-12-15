"""录制原理图两帧（SCH-26 分框前 / 分框后）。

关键技巧：原理图画布在 zoomToRegion / zoomToAllPrimitives 后不会重绘，
但「关闭标签页 -> 重新打开」会恢复默认视图（内容适配），与原始录制一致。
"""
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


def value_of(r):
    v = r.get('value')
    if v is None and 'error' in r:
        raise RuntimeError(str(r)[:400])
    return v


def reopen_schematic():
    """保存 -> 关闭标签页 -> 重新打开 -> 激活（恢复默认视图）。"""
    info = value_of(invoke(code="""
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const T=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(T);
await new Promise(r=>setTimeout(r,800));
let sv='';
try{ sv=await eda.sch_Document.save(); }catch(e){ sv='ERR '+String(e).slice(0,120); }
return {uuid:S.uuid, tab:T, save:String(sv)};""", timeout=180000))
    invoke(code="return await eda.dmt_EditorControl.closeDocument('%s');" % info['tab'], timeout=120000)
    time.sleep(2.0)
    newtab = value_of(invoke(code="""
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const T=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(T);
await new Promise(r=>setTimeout(r,2000));
return T;""", timeout=120000))
    time.sleep(2.0)
    return info, newtab


def grab(name):
    r = invoke(code_file=os.path.join(EV, 'cap_sch.js'), timeout=180000)
    v = r.get('value') or {}
    if not v.get('data'):
        raise RuntimeError('no image: ' + str(r)[:300])
    p = os.path.join(FRAMES, name + '.png')
    open(p, 'wb').write(base64.b64decode(v['data']))
    print('  saved %-16s %8d B  size=%s' % (name, os.path.getsize(p), Image.open(p).size))
    return p


def ink(p):
    im = Image.open(p).convert('L')
    w, h = im.size
    px = im.load()
    n = c = 0
    for y in range(0, h, 3):
        for x in range(0, w, 3):
            c += 1
            if px[x, y] < 200:
                n += 1
    return n / float(c)


def main():
    print('== 1. 移除功能分框 -> 录「无框成品」帧 ==')
    r = value_of(invoke(code="""
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const T=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(T);
let n=0;
for(const r of (await eda.sch_PrimitiveRectangle.getAll())||[]){try{await eda.sch_PrimitiveRectangle.delete(r.primitiveId);n++;}catch(e){}}
await new Promise(r=>setTimeout(r,1500));
return {deleted:n, now:(await eda.sch_PrimitiveRectangle.getAll()||[]).length};""", timeout=180000))
    print('   ', json.dumps(r, ensure_ascii=False))
    info, tab = reopen_schematic()
    print('   reopened tab:', tab, 'save:', info['save'])
    p1 = grab('12_final')
    print('   ink =', round(ink(p1), 4))

    print('== 2. 重建 SCH-26 功能分框 -> 录「功能分框」帧 ==')
    r = value_of(invoke(code_file=os.path.join(EV, 'draw_frames.js'), timeout=240000))
    print('   created:', len(r.get('created') or []), 'rects:', r.get('rects'), 'drcGroups:', r.get('drcGroups'))
    if r.get('rects') != 14:
        raise RuntimeError('功能分框重建失败 rects=%s' % r.get('rects'))
    info, tab = reopen_schematic()
    p2 = grab('13_sch_frames')
    print('   ink =', round(ink(p2), 4))

    print('== 3. 校验原理图最终状态 ==')
    r = value_of(invoke(code_file=os.path.join(EV, 'verify_sch2.js'), timeout=240000))
    print('   ', json.dumps(r, ensure_ascii=False))
    r = value_of(invoke(code="""
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const T=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(T);
const rects=await eda.sch_PrimitiveRectangle.getAll();
return {rects:(rects||[]).length, drc:(()=>0)()};""", timeout=180000))
    print('   rects =', r.get('rects'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
