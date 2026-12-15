"""重录 PCB 分步帧（收敛式抓帧）。

要点：
  1. 编辑器 TAB 的画布位图在 CLI 驱动下会返回陈旧内容，需要「缩放抖动」并
     反复重抓，直到画面内容断言满足（红铜占比 / 黑色占比 / 指纹变化）。
  2. 抓帧前先删除铜层/板框，抓帧后完整还原；还原后校验 DRC 0/0 + 铜长守恒。
"""
import json, os, subprocess, base64, time, sys, hashlib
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


def pxstats(im):
    px = list(im.convert('RGB').getdata())
    tot = max(1, len(px))
    red = sum(1 for r, g, b in px if r > 140 and g < 70 and b < 70) / tot
    nb = sum(1 for r, g, b in px if (r + g + b) > 40) / tot
    mag = sum(1 for r, g, b in px if r > 140 and g < 70 and b > 140) / tot
    return {'red': round(red, 4), 'nonblack': round(nb, 4), 'magenta': round(mag, 5)}


def select_layer(tab, lid):
    """把指定图层设为当前激活层——非激活层只画成半透明暗色，
    板框层若不激活就几乎看不见。"""
    invoke(code="await eda.dmt_EditorControl.activateDocument('%s');"
                 "try{await eda.pcb_Layer.selectLayer(%d);}catch(e){}"
                 "try{await eda.pcb_Layer.setLayerVisible(%d);}catch(e){}"
                 "return true;" % (tab, lid, lid), timeout=120000)
    time.sleep(0.6)


def autocrop(im, thresh=18, margin=10):
    g = im.convert('L')
    bbox = g.point(lambda p: 255 if p > thresh else 0).getbbox()
    if not bbox:
        return im
    l, t, r, b = bbox
    return im.crop((max(0, l - margin), max(0, t - margin),
                    min(im.size[0], r + margin), min(im.size[1], b + margin)))


def shake(tab):
    """缩放抖动，强制编辑器画布重绘。"""
    invoke(code="await eda.dmt_EditorControl.activateDocument('%s');"
                 "await eda.dmt_EditorControl.zoomToRegion('%s',{x1:0,y1:0,x2:150,y2:150});"
                 "await new Promise(r=>setTimeout(r,450));"
                 "await eda.dmt_EditorControl.zoomToAllPrimitives('%s');"
                 "await new Promise(r=>setTimeout(r,450));return true;" % (tab, tab, tab),
            timeout=120000)


def grab(tab):
    r = invoke(code_file=os.path.join(EVD, 'capture_tab.js'), args={'tabId': tab}, timeout=180000)
    v = r.get('value') or {}
    if not v.get('data'):
        raise RuntimeError('no image: ' + str(r)[:300])
    return base64.b64decode(v['data'])


def capture(tab, name, label, pred=None, ref_md5=None, tries=12):
    """反复抖动+抓帧，直到内容断言通过（或指纹与参考帧不同）。"""
    last = None
    for i in range(tries):
        shake(tab)
        time.sleep(1.0)
        data = grab(tab)
        md5 = hashlib.md5(data).hexdigest()
        tmp = os.path.join(FRAMES, '_tmp_' + name + '.png')
        open(tmp, 'wb').write(data)
        im = Image.open(tmp)
        st = pxstats(im)
        im = im.crop((22, 20, im.size[0], im.size[1]))   # 去掉标尺
        im = autocrop(im)
        p = os.path.join(FRAMES, name + '.png')
        im.save(p)
        last = (md5, st, p)
        ok_pred = pred(st) if pred else True
        ok_ref = (md5 != ref_md5) if ref_md5 else True
        if ok_pred and ok_ref:
            os.remove(tmp)
            print('  saved %-18s %7d B  try=%-2d  %s  %s' % (name, os.path.getsize(p), i + 1, st, label))
            return md5, st
        time.sleep(0.6)
    if os.path.exists(tmp):
        os.remove(tmp)
    md5, st, p = last
    print('  WARN %-18s %7d B  (未收敛) %s  %s' % (name, os.path.getsize(p), st, label))
    return md5, st


def settle(tab, sec=3.0):
    invoke(code="await eda.dmt_EditorControl.activateDocument('%s');"
                 "try{await eda.pcb_PrimitivePour.rebuildAllCopperRegions();}catch(e){}"
                 "await new Promise(r=>setTimeout(r,%d));return true;" % (tab, int(sec * 1000)),
            timeout=180000)
    time.sleep(0.8)


def main():
    subprocess.run([sys.executable, os.path.join(EV, 'gen_restore.py')], check=True)
    t = value_of(invoke(code_file=os.path.join(EV, 'probe_pcb_tabs.js')))
    TAB = t['TAB']
    print('   TAB =', TAB)

    print('== 1. 还原到完整成品态 ==')
    r = value_of(invoke(code_file=os.path.join(EV, 'restore_copper.js'), timeout=600000))
    print('   st  :', json.dumps(r['st'], ensure_ascii=False)[:240])
    print('   left:', json.dumps(r['left'], ensure_ascii=False))
    settle(TAB, 4.0)

    print('== 2. 录制【全铜成品】帧 ==')
    select_layer(TAB, 1)   # Top Layer 激活 -> 顶层铺铜呈亮红
    md5_16, _ = capture(TAB, '16_pcb_routing', '成品：484 走线 / 75 过孔 / 2 铺铜（DRC 0/0）',
                        pred=lambda s: s['red'] > 0.30)

    print('== 3. 删除全部铜层与板框 -> 录制【器件布局】帧 ==')
    r = value_of(invoke(code_file=os.path.join(EV, 'strip_all.js'), args={'keepOutline': False}))
    print('   left:', json.dumps(r['left'], ensure_ascii=False))
    settle(TAB, 2.0)
    select_layer(TAB, 3)   # Top Silkscreen 激活 -> 丝印亮黄
    md5_14, _ = capture(TAB, '14_pcb_placement', '78 器件布局（未布线，蓝色为飞线）',
                        pred=lambda s: s['red'] < 0.15 and s['nonblack'] < 0.50,
                        ref_md5=md5_16)

    print('== 4. 还原板框 -> 录制【板框】帧 ==')
    r = value_of(invoke(code_file=os.path.join(EV, 'restore_outline.js')))
    print('   outline ok=%s polys=%s' % (r.get('ok'), r.get('polys')))
    settle(TAB, 2.0)
    select_layer(TAB, 11)  # Board Outline 激活 -> 板框呈亮品红
    md5_15, _ = capture(TAB, '15_pcb_outline', '器件布局 + 板框（未布线）',
                        pred=lambda s: s['red'] < 0.15 and s['nonblack'] < 0.50 and s['magenta'] > 0.004,
                        ref_md5=md5_14)

    print('== 5. 完整还原铜层 ==')
    r = value_of(invoke(code_file=os.path.join(EV, 'restore_copper.js'), timeout=600000))
    print('   st  :', json.dumps(r['st'], ensure_ascii=False)[:240])
    print('   left:', json.dumps(r['left'], ensure_ascii=False))
    settle(TAB, 5.0)

    print('== 6. 校验（DRC 完整口径 / 飞线 / 计数 / 铜长守恒）==')
    r = value_of(invoke(code_file=os.path.join(EV, 'final_verify.js'), timeout=300000))
    pcb = r.get('pcb') or r
    print('   ', json.dumps(pcb, ensure_ascii=False))

    import math
    from collections import defaultdict
    bk = json.load(open(os.path.join(EV, 'final_copper_backup.json'), encoding='utf-8'))
    cur = value_of(invoke(code_file=os.path.join(EV, 'dump_lines.js'), timeout=180000))['lines']
    nb, nc = defaultdict(float), defaultdict(float)
    for l in bk['lines']:
        nb[l['net']] += math.hypot(l['x2'] - l['x1'], l['y2'] - l['y1'])
    for l in cur:
        nc[l['net']] += math.hypot(l['ex'] - l['sx'], l['ey'] - l['sy'])
    ldiff = {k: round(nb[k] - nc.get(k, 0), 3) for k in nb if abs(nb[k] - nc.get(k, 0)) > 0.01}
    len_report = {'backupSegs': len(bk['lines']), 'nowSegs': len(cur),
                  'backupTotalLen': round(sum(nb.values()), 4), 'nowTotalLen': round(sum(nc.values()), 4),
                  'perNetLenDiff': ldiff}
    print('   铜长守恒:', json.dumps(len_report, ensure_ascii=False))
    json.dump({'verify': pcb, 'copperLength': len_report,
               'frames': {'16_pcb_routing': md5_16, '14_pcb_placement': md5_14, '15_pcb_outline': md5_15}},
              open(os.path.join(EV, 'final_verify_after_recapture.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    ok = (pcb.get('drcFullItems') == 0 and pcb.get('drcFullGroups') == 0 and pcb.get('ratlines') == 0
          and pcb.get('vias') == 75 and pcb.get('pours') == 2 and pcb.get('poured') == 2
          and pcb.get('components') == 78 and not ldiff
          and abs(len_report['backupTotalLen'] - len_report['nowTotalLen']) < 0.01
          and len({md5_16, md5_14, md5_15}) == 3)
    print('   RESTORE_OK =', ok)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
