"""录制 PCB「布局过程 + 布线过程」分步帧（收敛式抓帧版）。

关键结论（实测）：
  * 编辑器 TAB 的画布位图在 CLI 驱动下对「缩放抖动 / 切换激活图层」完全无响应；
    唯一能强制重绘的手段是 **关闭并重新打开该 PCB 标签页**（原理图上同样有效）。
  * 因此每帧的抓取流程：closeDocument -> openDocument -> zoomToAllPrimitives ->
    getCurrentRenderedAreaImage -> 校验指纹与上一帧不同，不一致则重试。

无损性设计：
  * 布局：78 器件用 modify() 暂存到板框正上方的「料架区」，再按 (Y降序,X升序)
    分 8 批逐批移回原位。所有器件始终可见 => zoomToAll 视野恒定 => GIF 无取景跳变。
  * 布线：清空铜层后按网络优先级把 492 条走线 + 75 过孔分 8 批创建。
  * 收尾用 restore_copper.js 完整还原（含铺铜 + 覆铜重算），并校验
    DRC 0/0 + 飞线 0 + 计数。
"""
import json, os, subprocess, base64, time, sys, hashlib
from PIL import Image

EV = os.path.dirname(os.path.abspath(__file__))
EVD = os.path.dirname(EV)
CLI = 'E:/Software/lceda-pro/lceda-pro.exe'
SESSION = 'f7d8d097-a01f-4663-b613-efae0fe00149'
FRAMES = os.path.join(EVD, 'gif_frames')
OUT_W, OUT_H = 1400, 790

# 板框（mil，内部坐标）
B_X1, B_X2 = 275.0, 275.0 + 3543.3071
B_Y1, B_Y2 = 155.0, 2123.5039
# 料架区（板框正上方）
STAGE_X0, STAGE_DX = 300.0, 200.0
STAGE_Y0, STAGE_DY = 2250.0, 200.0
STAGE_COLS = 13
NPLACE = 8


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


def save_pcb():
    """把当前内存中的模型状态落盘 —— reopen 后重载的是「已保存版本」，
    因此每帧抓取前必须先保存，否则抓到的会是上一次保存的旧画面。"""
    invoke(code="const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];"
                "const T=await eda.dmt_EditorControl.openDocument(P.uuid);"
                "await eda.dmt_EditorControl.activateDocument(T);"
                "await new Promise(r=>setTimeout(r,500));"
                "const s=await eda.pcb_Document.save();"
                "await new Promise(r=>setTimeout(r,1200));return String(s);", timeout=180000)


def reopen_pcb(tab):
    """关闭并重开 PCB 标签页 —— 唯一能强制画布重绘的手段。返回新 tabId。"""
    try:
        invoke(code="await eda.dmt_EditorControl.closeDocument('%s');return true;" % tab, timeout=120000)
    except Exception:
        pass
    time.sleep(1.2)
    r = invoke(code="const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];"
                    "const T=await eda.dmt_EditorControl.openDocument(P.uuid);"
                    "await eda.dmt_EditorControl.activateDocument(T);"
                    "await new Promise(r=>setTimeout(r,1500));return T;", timeout=120000)
    return r


def capture(tab, name, label, prev_md5=None, tries=5):
    """保存 -> 重开标签页 -> zoomAll -> 抓帧，直到指纹与上一帧不同。返回 (新tab, md5)。"""
    md5 = None
    for i in range(tries):
        save_pcb()
        tab = reopen_pcb(tab)
        view = invoke(code="await eda.dmt_EditorControl.activateDocument('%s');"
                           "const b=await eda.dmt_EditorControl.zoomToAllPrimitives('%s');"
                           "await new Promise(r=>setTimeout(r,700));"
                           "return JSON.parse(JSON.stringify(b));" % (tab, tab), timeout=120000)
        time.sleep(1.1)
        r = invoke(code_file=os.path.join(EVD, 'capture_tab.js'), args={'tabId': tab}, timeout=180000)
        data = base64.b64decode(r['data'] if 'data' in r else r['value']['data'])
        md5 = hashlib.md5(data).hexdigest()
        if prev_md5 is None or md5 != prev_md5:
            break
        print('      (重试 %d：画面未更新)' % (i + 1))
        time.sleep(0.8)

    tmp = os.path.join(EV, '_proc_tmp.png')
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
    print('    saved %-22s %8d B  md5=%s  %s' % (name, os.path.getsize(p), md5[:10], label))
    return tab, md5


def move(comps):
    moves = [{'pid': c['pid'], 'x': c['x'], 'y': c['y']} for c in comps]
    return invoke(code_file=os.path.join(EV, 'move_comps.js'), args={'moves': moves}, timeout=400000)


def main():
    cback = json.load(open(os.path.join(EV, 'final_components_backup.json'), encoding='utf-8'))
    comps = cback['comps']
    cop = json.load(open(os.path.join(EV, 'final_copper_backup.json'), encoding='utf-8'))
    lines, vias = cop['lines'], cop['vias']

    TAB = invoke(code_file=os.path.join(EV, 'probe_pcb_tabs.js'))['TAB']
    print('TAB =', TAB, '| 器件', len(comps), '| 走线', len(lines), '| 过孔', len(vias))

    stage = {}
    for i, c in enumerate(comps):
        stage[c['PrimitiveId']] = (STAGE_X0 + (i % STAGE_COLS) * STAGE_DX,
                                   STAGE_Y0 + (i // STAGE_COLS) * STAGE_DY)

    print('\n[1] 清空铜层（保留板框）')
    r = invoke(code_file=os.path.join(EV, 'strip_all2.js'), args={'keepOutline': True}, timeout=400000)
    print('    left =', json.dumps(r['left'], ensure_ascii=False))
    if r['left']['lines'] or r['left']['vias'] or r['left']['pours'] or r['left']['poured']:
        raise SystemExit('清场未彻底：' + json.dumps(r['left'], ensure_ascii=False))

    print('\n[2] 全部器件暂存到料架区')
    r = move([{'pid': k, 'x': v[0], 'y': v[1]} for k, v in stage.items()])
    print('    moved ok=%s fail=%s' % (r['ok'], r['fail']))
    TAB, prev = capture(TAB, 'pcb_00_empty', '空板：仅板框（78 器件待摆放）')

    print('\n[3] 分批摆放器件（%d 批）' % NPLACE)
    ordered = sorted(comps, key=lambda c: (-c['Y'], c['X']))
    step = (len(ordered) + NPLACE - 1) // NPLACE
    for b in range(NPLACE):
        batch = ordered[b*step:(b+1)*step]
        if not batch:
            continue
        r = move([{'pid': c['PrimitiveId'], 'x': c['X'], 'y': c['Y']} for c in batch])
        names = ','.join(c['Designator'] for c in batch)
        print('    批%d: %d 个 [%s] ok=%s' % (b+1, len(batch), names, r['ok']))
        TAB, prev = capture(TAB, 'pcb_%02d_place%d' % (b+1, b+1),
                            '布局 %d/%d：%s' % (b+1, NPLACE, names), prev)

    print('\n[4] 分批布线')
    prio = ['VBUS', '+3V3', '+12V', 'GND']
    nets = []
    for l in lines:
        if l['net'] not in nets:
            nets.append(l['net'])
    order = [n for n in prio if n in nets] + sorted([n for n in nets if n not in prio])
    per = max(1, (len(lines) + NPLACE - 1) // NPLACE)
    batches = [[] for _ in range(NPLACE)]
    cur = 0
    for n in order:
        segs = [l for l in lines if l['net'] == n]
        if batches[cur] and len(batches[cur]) + len(segs) > per:
            cur = min(cur + 1, NPLACE - 1)
        batches[cur].extend(segs)
    for b, segs in enumerate(batches):
        if not segs:
            continue
        vs = [v for v in vias if v['net'] in {s['net'] for s in segs}]
        r = invoke(code_file=os.path.join(EV, 'add_copper_batch.js'),
                   args={'lines': segs, 'vias': vs}, timeout=400000)
        nn = sorted({s['net'] for s in segs})
        print('    批%d: %d 线 / %d 过孔  %s  -> %s' % (b+1, len(segs), len(vs),
              ','.join(nn[:5]) + ('…' if len(nn) > 5 else ''), json.dumps(r['left'], ensure_ascii=False)))
        if r['st']['lineFail'] or r['st']['viaFail']:
            print('      ERR', json.dumps(r['st'], ensure_ascii=False)[:300])
        TAB, prev = capture(TAB, 'pcb_%02d_route%d' % (b+1, b+1),
                            '布线 %d/%d：%d 段走线' % (b+1, NPLACE, len(segs)), prev)

    print('\n[5] 完整还原铜层（含铺铜 + 覆铜重算）')
    r = invoke(code_file=os.path.join(EV, 'restore_copper.js'), timeout=600000)
    print('    st =', json.dumps(r['st'], ensure_ascii=False)[:180], ' left =', json.dumps(r['left'], ensure_ascii=False))
    TAB, prev = capture(TAB, 'pcb_%02d_done' % (NPLACE + 1),
                        '布线完成：+2 铺铜 + 覆铜（成品 DRC 0/0）', prev)

    print('\n[6] 校验')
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
