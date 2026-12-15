"""重录 PCB 分步帧：真实「删除铜层 -> 截图 -> 完整还原」递进。

安全策略：
  1. 先从 final_copper_backup.json 生成 restore_copper.js（完整还原）
  2. 录制顺序：全铜 -> 布局(无铜无板框) -> 板框 -> 布线
  3. 每一步删除前都有备份，脚本最后必须校验并还原到 DRC 0/0
"""
import json, os, subprocess, base64, time, sys
from PIL import Image

EV = os.path.dirname(os.path.abspath(__file__))
EVD = os.path.dirname(EV)
CLI = 'E:/Software/lceda-pro/lceda-pro.exe'
SESSION = 'f7d8d097-a01f-4663-b613-efae0fe00149'
FRAMES = os.path.join(EVD, 'gif_frames')
CROP = (30, 24, 0, 0)   # 裁掉标尺边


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


def autocrop(im, thresh=18, margin=10):
    """裁掉预览图的黑色留白，保留板子区域。"""
    g = im.convert('L')
    bbox = g.point(lambda p: 255 if p > thresh else 0).getbbox()
    if not bbox:
        return im
    l, t, r, b = bbox
    l = max(0, l - margin); t = max(0, t - margin)
    r = min(im.size[0], r + margin); b = min(im.size[1], b + margin)
    return im.crop((l, t, r, b))


def capture(prev, name, label='', crop=True):
    """从 PCB 2D 预览页抓帧——预览页会实时反映模型状态，
    而编辑器 TAB 的画布在 CLI 驱动下会返回陈旧位图。"""
    invoke(code="await eda.dmt_EditorControl.activateDocument('%s');"
                 "await eda.dmt_EditorControl.zoomToAllPrimitives('%s');return true;" % (prev, prev),
            timeout=120000)
    time.sleep(1.5)
    r = invoke(code_file=os.path.join(EVD, 'capture_tab.js'), args={'tabId': prev}, timeout=180000)
    v = r.get('value') or {}
    if not v.get('data'):
        raise RuntimeError('no image: ' + str(r)[:300])
    p = os.path.join(FRAMES, name + '.png')
    open(p, 'wb').write(base64.b64decode(v['data']))
    if crop:
        im = Image.open(p)
        autocrop(im).save(p)
    print('  saved %-20s %8d bytes  %s' % (name, os.path.getsize(p), label))
    return p


def settle(tab, sec=3.0):
    """等待铺铜区域重建稳定，并强制重绘。"""
    invoke(code="await eda.dmt_EditorControl.activateDocument('%s');"
                 "try{await eda.pcb_PrimitivePour.rebuildAllCopperRegions();}catch(e){}"
                 "await new Promise(r=>setTimeout(r,%d));return true;" % (tab, int(sec * 1000)),
            timeout=180000)
    time.sleep(1.0)


def main():
    print('== 0. 生成还原脚本 ==')
    subprocess.run([sys.executable, os.path.join(EV, 'gen_restore.py')], check=True)

    t = value_of(invoke(code_file=os.path.join(EV, 'probe_pcb_tabs.js')))
    TAB = t['TAB']
    PREV = t['previewTab']
    print('   TAB =', TAB)
    print('   PREV=', PREV)

    print('== 1. 先把板子还原到完整成品态 ==')
    r = value_of(invoke(code_file=os.path.join(EV, 'restore_copper.js'), timeout=600000))
    print('   st  :', json.dumps(r['st'], ensure_ascii=False)[:260])
    print('   left:', json.dumps(r['left'], ensure_ascii=False))
    settle(TAB, 4.0)

    print('== 2. 录制【全铜成品】帧 ==')
    capture(PREV, '16_pcb_routing', '成品：492 走线 / 75 过孔 / 2 铺铜（DRC 0/0）')

    print('== 3. 删除全部铜层与板框 -> 录制【器件布局】帧 ==')
    r = value_of(invoke(code_file=os.path.join(EV, 'strip_all.js'), args={'keepOutline': False}))
    print('   deleted:', json.dumps(r['deleted'], ensure_ascii=False)[:200])
    print('   left   :', json.dumps(r['left'], ensure_ascii=False))
    settle(TAB, 2.0)
    capture(PREV, '14_pcb_placement', '78 器件布局（未布线，蓝色为飞线）')

    print('== 4. 还原板框 -> 录制【板框】帧 ==')
    r = value_of(invoke(code_file=os.path.join(EV, 'restore_outline.js')))
    print('   outline ok=%s polys=%s' % (r.get('ok'), r.get('polys')))
    settle(TAB, 2.0)
    capture(PREV, '15_pcb_outline', '器件布局 + 板框（未布线）')

    print('== 5. 完整还原铜层 ==')
    r = value_of(invoke(code_file=os.path.join(EV, 'restore_copper.js'), timeout=600000))
    print('   st  :', json.dumps(r['st'], ensure_ascii=False)[:260])
    print('   left:', json.dumps(r['left'], ensure_ascii=False))
    settle(TAB, 5.0)

    print('== 5. 校验（DRC 完整口径 / 飞线 / 计数 / 铜长守恒）==')
    r = value_of(invoke(code_file=os.path.join(EV, 'final_verify.js'), timeout=300000))
    pcb = r.get('pcb') or r
    print('   ', json.dumps(pcb, ensure_ascii=False))

    # 铜长守恒校验（EDA 会自动合并共线走线，故按长度而非段数比对）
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

    json.dump({'verify': r, 'copperLength': len_report},
              open(os.path.join(EV, 'final_verify_after_recapture.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    ok = (pcb.get('drcFullItems') == 0 and pcb.get('drcFullGroups') == 0 and pcb.get('ratlines') == 0
          and pcb.get('vias') == 75 and pcb.get('pours') == 2 and pcb.get('poured') == 2
          and pcb.get('components') == 78 and not ldiff
          and abs(len_report['backupTotalLen'] - len_report['nowTotalLen']) < 0.01)
    print('   RESTORE_OK =', ok)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
