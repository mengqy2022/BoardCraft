"""录制 PCB「布局过程 + 布线过程」分步帧。

思路（全部无损、可回滚）：
  * 布局：78 个器件先用 modify() 暂存到板框正上方的固定「料架区」，
    再按 (Y 降序, X 升序) 分 8 批逐批移回原位 —— 每批抓一帧，
    形成真实的「逐块摆放」过程。所有器件始终可见，zoomToAll 视野恒定，
    GIF 不会出现取景跳变。
  * 布线：清空铜层后，按网络优先级（VBUS/+3V3/+12V/GND 优先，其余按字母）
    把 492 条走线 + 75 过孔分 8 批创建，每批抓一帧。
  * 最后用 restore_copper.js 完整还原（含铺铜 + 覆铜重算）抓成品帧，
    再校验 DRC 0/0 + 飞线 0 + 铜长守恒。

取景：用 zoomToAllPrimitives 返回的视图 mil 范围 + 板框已知尺寸，
      程序化换算出板框像素 bbox 并裁剪，各帧尺寸统一。
"""
import json, os, subprocess, base64, time, sys
from PIL import Image

EV = os.path.dirname(os.path.abspath(__file__))
EVD = os.path.dirname(EV)
CLI = 'E:/Software/lceda-pro/lceda-pro.exe'
SESSION = 'f7d8d097-a01f-4663-b613-efae0fe00149'
FRAMES = os.path.join(EVD, 'gif_frames')
OUT_W, OUT_H = 1400, 790          # 统一输出尺寸

# 板框（mil，内部坐标）
B_X1, B_X2 = 275.0, 275.0 + 3543.3071
B_Y1, B_Y2 = 155.0, 2123.5039
# 料架区（板框正上方，x 保持在板框内以免拉大视野宽度）
STAGE_X0, STAGE_DX = 300.0, 200.0
STAGE_Y0, STAGE_DY = 2250.0, 200.0
STAGE_COLS = 13

DRY = '--dry' in sys.argv


def invoke(code=None, code_file=None, args=None, timeout=300000):
    cmd = [CLI, 'invoke', '--session', SESSION, '--timeout', str(timeout)]
    cmd += ['--code-file', code_file] if code_file else ['--code', code]
    if args is not None:
        cmd += ['--args', json.dumps(args)]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    ls = [l for l in p.stdout.splitlines() if l.startswith('{"ok"')]
    if not ls:
        raise RuntimeError((p.stdout + p.stderr)[:800])
    return json.loads(ls[-1])['value']


def zoom_all(tab):
    return invoke(code="await eda.dmt_EditorControl.activateDocument('%s');"
                       "const b=await eda.dmt_EditorControl.zoomToAllPrimitives('%s');"
                       "await new Promise(r=>setTimeout(r,700));return JSON.parse(JSON.stringify(b));" % (tab, tab),
                     timeout=120000)


def capture(tab, name, label=''):
    """抓帧并按板框范围裁剪、统一尺寸。"""
    view = zoom_all(tab)
    time.sleep(1.0)
    r = invoke(code_file=os.path.join(EVD, 'capture_tab.js'), args={'tabId': tab}, timeout=180000)
    data = base64.b64decode(r['data'] if 'data' in r else r['value']['data'])
    tmp = os.path.join(EV, '_proc_tmp.png')
    open(tmp, 'wb').write(data)
    im = Image.open(tmp).convert('RGB')
    W, H = im.size
    sx = W / float(view['right'] - view['left'])
    sy = H / float(view['top'] - view['bottom'])
    px0 = int((B_X1 - view['left']) * sx) - 12
    px1 = int((B_X2 - view['left']) * sx) + 12
    py0 = int((view['top'] - B_Y2) * sy) - 12
    py1 = int((view['top'] - B_Y1) * sy) + 12
    px0 = max(0, px0); py0 = max(0, py0)
    px1 = min(W, px1); py1 = min(H, py1)
    if px1 - px0 < 40 or py1 - py0 < 40:
        print('    !! 裁剪范围异常', (px0, py0, px1, py1))
        im.save(tmp)
    im = im.crop((px0, py0, px1, py1)).resize((OUT_W, OUT_H), Image.LANCZOS)
    p = os.path.join(FRAMES, name + '.png')
    im.save(p)
    print('    saved %-24s %8d B  %s' % (name, os.path.getsize(p), label))
    return p


def move(comps):
    """把器件移动到指定坐标（comp: {PrimitiveId,x,y}）"""
    moves = [{'pid': c['PrimitiveId'], 'x': c['x'], 'y': c['y']} for c in comps]
    r = invoke(code_file=os.path.join(EV, 'move_comps.js'), args={'moves': moves}, timeout=300000)
    return r


def main():
    cback = json.load(open(os.path.join(EV, 'final_components_backup.json'), encoding='utf-8'))
    comps = cback['comps']
    cop = json.load(open(os.path.join(EV, 'final_copper_backup.json'), encoding='utf-8'))
    lines, vias = cop['lines'], cop['vias']

    TAB = invoke(code_file=os.path.join(EV, 'probe_pcb_tabs.js'))['TAB']
    print('TAB =', TAB, ' components =', len(comps), ' lines =', len(lines), ' vias =', len(vias))

    # 料架坐标
    stage = {}
    for i, c in enumerate(comps):
        stage[c['PrimitiveId']] = (STAGE_X0 + (i % STAGE_COLS) * STAGE_DX,
                                   STAGE_Y0 + (i // STAGE_COLS) * STAGE_DY)

    # ---- 阶段 1：清空铜层，保留板框 ----
    print('\n[1] 清空铜层（保留板框）')
    r = invoke(code_file=os.path.join(EV, 'strip_all.js'), args={'keepOutline': True}, timeout=300000)
    print('    left =', json.dumps(r['left'], ensure_ascii=False))

    # ---- 阶段 2：全部器件暂存到料架 -> 空板帧 ----
    print('\n[2] 全部器件暂存到料架区')
    r = move([{'PrimitiveId': k, 'x': v[0], 'y': v[1]} for k, v in stage.items()])
    print('    moved ok =', r['ok'], ' fail =', r['fail'])
    capture(TAB, 'pcb_00_empty', '空板：仅板框（78 器件待摆放）')

    # ---- 阶段 3：分批摆放 ----
    ordered = sorted(comps, key=lambda c: (-c['Y'], c['X']))
    NPLACE = 8
    step = (len(ordered) + NPLACE - 1) // NPLACE
    print('\n[3] 分批摆放器件（每批 %d 个，共 %d 批）' % (step, NPLACE))
    for b in range(NPLACE):
        batch = ordered[b*step:(b+1)*step]
        if not batch:
            continue
        r = move([{'PrimitiveId': c['PrimitiveId'], 'x': c['X'], 'y': c['Y']} for c in batch])
        names = ','.join(c['Designator'] for c in batch)
        print('    批%d: %d 个 [%s] ok=%s' % (b+1, len(batch), names, r['ok']))
        capture(TAB, 'pcb_%02d_place%d' % (b+1, b+1), '布局 %d/%d：%s' % (b+1, NPLACE, names))

    # ---- 阶段 4：布线分批 ----
    print('\n[4] 分批布线')
    prio = ['VBUS', '+3V3', '+12V', 'GND']
    nets = []
    for l in lines:
        if l['net'] not in nets:
            nets.append(l['net'])
    rest = sorted([n for n in nets if n not in prio])
    order = [n for n in prio if n in nets] + rest
    batches = [[] for _ in range(NPLACE)]
    per = max(1, (len(lines) + NPLACE - 1) // NPLACE)
    # 保持网络完整：按网络整体分配，不拆散同网络的段
    cur = 0
    for n in order:
        segs = [l for l in lines if l['net'] == n]
        if len(batches[cur]) + len(segs) > per and batches[cur]:
            cur = min(cur + 1, NPLACE - 1)
        batches[cur].extend(segs)
    for b, segs in enumerate(batches):
        if not segs:
            continue
        vs = [v for v in vias if v['net'] in {s['net'] for s in segs}]
        r = invoke(code_file=os.path.join(EV, 'add_copper_batch.js'),
                   args={'lines': segs, 'vias': vs}, timeout=300000)
        nn = sorted({s['net'] for s in segs})
        print('    批%d: %d 线 / %d 过孔  网络 %s  -> %s' % (b+1, len(segs), len(vs), ','.join(nn[:6]) + ('…' if len(nn) > 6 else ''), json.dumps(r['left'], ensure_ascii=False)))
        if r['st']['lineFail'] or r['st']['viaFail']:
            print('      ERR', json.dumps(r['st'], ensure_ascii=False)[:300])
        capture(TAB, 'pcb_%02d_route%d' % (b+1, b+1), '布线 %d/%d：%d 段走线' % (b+1, NPLACE, len(segs)))

    # ---- 阶段 5：完整还原（含铺铜）-> 成品帧 ----
    print('\n[5] 完整还原铜层（含铺铜 + 覆铜重算）')
    r = invoke(code_file=os.path.join(EV, 'restore_copper.js'), timeout=600000)
    print('    st =', json.dumps(r['st'], ensure_ascii=False)[:200], ' left =', json.dumps(r['left'], ensure_ascii=False))
    capture(TAB, 'pcb_%02d_done' % (NPLACE + 1), '布线完成：+2 铺铜 + 覆铜（成品）')

    # ---- 阶段 6：校验 ----
    print('\n[6] 校验（DRC 完整口径 / 飞线 / 计数 / 铜长守恒）')
    v = invoke(code_file=os.path.join(EV, 'final_verify.js'), timeout=600000)
    pcb = v.get('pcb') or v
    print('   ', json.dumps(pcb, ensure_ascii=False))
    json.dump(v, open(os.path.join(EV, 'final_verify_after_process.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ok = (pcb.get('drcFullItems') == 0 and pcb.get('drcFullGroups') == 0 and pcb.get('ratlines') == 0
          and pcb.get('components') == 78 and pcb.get('vias') == 75
          and pcb.get('pours') == 2 and pcb.get('poured') == 2)
    print('    PROCESS_OK =', ok)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
