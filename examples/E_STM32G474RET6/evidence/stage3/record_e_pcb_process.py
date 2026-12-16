"""例子 E：录制 PCB「元器件布局 + 布线 + 铺铜」一步一步制作过程帧。

无损性设计（沿用例子 D 的收敛式抓帧结论）：
  * 唯一能强制画布重绘的手段是 closeDocument -> openDocument。
  * 布局：57 器件先用 modify() 暂存到板框正上方「料架区」，再按功能分批移回原位，
    所有器件始终可见 => zoomToAll 视野恒定 => 帧间无取景跳变。
  * 布线：清空铜层后按网络分 8 批创建 1729 段走线 + 208 过孔。
  * 收尾用全量还原脚本还原（含 2 块 GND 铺铜 + 覆铜重算），并校验计数与飞线。
"""
import json, os, sys, time
import e_pipeline as E
import e_gen_batch as G

HERE = os.path.dirname(os.path.abspath(__file__))
EV = os.path.dirname(HERE)
FRAMES = E.FRAMES
os.makedirs(FRAMES, exist_ok=True)

# 板框（内部坐标 mil）：45mm x 70mm，圆角 3mm
B_X1, B_X2, B_Y1, B_Y2 = 0.0, 1771.6545, 0.0, 2755.907
BOUNDS = (B_X1, B_X2, B_Y1, B_Y2)
OUT_W, OUT_H = 643, 1000

# 料架区（板框正上方，视野内恒定可见）
STAGE_X0, STAGE_DX, STAGE_COLS = 20.0, 175.0, 10
STAGE_Y0, STAGE_DY = 2950.0, 175.0
NPLACE, NROUTE = 8, 8

MANIFEST = []


def frame(tab, prev, name, action, detail):
    tab, md5 = E.capture(tab, name, action, BOUNDS, (OUT_W, OUT_H), prev)
    MANIFEST.append({'frame': name, 'action': action, 'detail': detail,
                     'file': os.path.join(FRAMES, name + '.png')})
    return tab, md5


def main():
    b = json.load(open(os.path.join(HERE, 'e_full_backup.json'), encoding='utf-8'))
    comps, lines, vias, pours = b['components'], b['lines'], b['vias'], b['pours']
    print('备份:', b['counts'], flush=True)

    TAB = E.invoke(code_file=os.path.join(HERE, 'probe_e_state.js'), timeout=400000)['TAB']
    print('TAB =', TAB, flush=True)

    stage = {}
    for i, c in enumerate(comps):
        stage[c['primitiveId']] = (STAGE_X0 + (i % STAGE_COLS) * STAGE_DX,
                                   STAGE_Y0 + (i // STAGE_COLS) * STAGE_DY)

    print('\n[1] 清空铜层（保留板框与器件）', flush=True)
    r = E.invoke(code_file=os.path.join(HERE, 'e_strip.js'), timeout=600000)
    print('    left =', json.dumps(r['left'], ensure_ascii=False), flush=True)
    if any(r['left'][k] for k in ('lines', 'vias', 'pours', 'poured')):
        raise SystemExit('清场未彻底')

    print('\n[2] 器件全部暂存到料架区', flush=True)
    r = E.invoke(code_file=os.path.join(HERE, 'e_move.js'),
                 args={'moves': [{'pid': p, 'x': v[0], 'y': v[1]} for p, v in stage.items()]},
                 timeout=600000)
    print('    ok=%s fail=%s' % (r['ok'], json.dumps(r['fail'], ensure_ascii=False)), flush=True)
    TAB, prev = frame(TAB, None, 'pcb_00_empty', '空板：45×70mm 圆角板框',
                      '嘉立创EDA 专业版 · STM32G474RET6 开发板 · 57 个器件待摆放')

    print('\n[3] 分批摆放元器件（%d 批）' % NPLACE, flush=True)
    # 按 Y 降序、X 升序：自上而下逐批出现
    ordered = sorted(comps, key=lambda c: (-c['y'], c['x']))
    step = (len(ordered) + NPLACE - 1) // NPLACE
    for i in range(NPLACE):
        batch = ordered[i*step:(i+1)*step]
        if not batch:
            continue
        r = E.invoke(code_file=os.path.join(HERE, 'e_move.js'),
                     args={'moves': [{'pid': c['primitiveId'], 'x': c['x'], 'y': c['y'],
                                      'lock': bool(c.get('primitiveLock'))} for c in batch]},
                     timeout=600000)
        names = ','.join(c.get('designator', '?') for c in batch)
        print('    批%d: %d 个 [%s] ok=%s' % (i+1, len(batch), names[:110], r['ok']), flush=True)
        TAB, prev = frame(TAB, prev, 'pcb_%02d_place%d' % (i+1, i+1),
                          '布局 %d/%d：摆放 %d 个元器件' % (i+1, NPLACE, len(batch)),
                          names[:90])

    print('\n[4] 分批布线（%d 批）' % NROUTE, flush=True)
    prio = ['+3V3', '+5V', 'VBUS1', 'VBUS2', 'VBAT', 'A3V3', 'GND']
    nets = []
    for l in lines:
        if l['net'] not in nets:
            nets.append(l['net'])
    order = [n for n in prio if n in nets] + sorted([n for n in nets if n not in prio])
    per = max(1, (len(lines) + NROUTE - 1) // NROUTE)
    batches = [[] for _ in range(NROUTE)]
    cur = 0
    for n in order:
        segs = [l for l in lines if l['net'] == n]
        if batches[cur] and len(batches[cur]) + len(segs) > per:
            cur = min(cur + 1, NROUTE - 1)
        batches[cur].extend(segs)
    for i, segs in enumerate(batches):
        if not segs:
            continue
        ns = {s['net'] for s in segs}
        vs = [v for v in vias if v['net'] in ns]
        js = os.path.join(HERE, '_e_batch_%d.js' % (i+1))
        G.gen(js, segs, vs, [])
        r = E.invoke(code_file=js, timeout=600000)
        nn = sorted(ns)
        print('    批%d: %d 线 / %d 过孔 %s -> %s' % (i+1, len(segs), len(vs),
              ','.join(nn[:4]) + ('…' if len(nn) > 4 else ''), json.dumps(r['st'], ensure_ascii=False)[:200]), flush=True)
        TAB, prev = frame(TAB, prev, 'pcb_%02d_route%d' % (NPLACE+i+1, i+1),
                          '布线 %d/%d：%d 段走线' % (i+1, NROUTE, len(segs)),
                          '网络：' + ','.join(nn[:6]) + ('…' if len(nn) > 6 else ''))

    print('\n[5] 全量还原（含 2 块 GND 铺铜 + 覆铜重算）', flush=True)
    js = os.path.join(HERE, '_e_restore.js')
    G.gen(js, lines, vias, pours, rebuild=True, strip_first=True)
    r = E.invoke(code_file=js, timeout=900000)
    print('    st =', json.dumps(r['st'], ensure_ascii=False)[:220],
          ' left =', json.dumps(r['left'], ensure_ascii=False), flush=True)
    TAB, prev = frame(TAB, prev, 'pcb_%02d_done' % (NPLACE+NROUTE+1),
                      '布线完成：双面 GND 铺铜 + 覆铜重算',
                      '1729 段走线 / 208 过孔 / 2 块铺铜 · 飞线 0')

    print('\n[6] 器件锁状态与最终校验', flush=True)
    v = E.invoke(code_file=os.path.join(HERE, 'probe_e_state.js'), timeout=600000)
    print('   ', json.dumps({'counts': v['counts'], 'ratTotal': v['ratTotal'],
                             'drcGroups': v['drcGroups']}, ensure_ascii=False), flush=True)
    json.dump(v, open(os.path.join(HERE, 'e_verify_after_process.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    json.dump(MANIFEST, open(os.path.join(FRAMES, 'manifest.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('\n帧数 =', len(MANIFEST), '->', os.path.join(FRAMES, 'manifest.json'), flush=True)
    ok = (v['counts']['comps'] == 57 and v['counts']['lines'] == 1729
          and v['counts']['vias'] == 208 and v['counts']['pours'] == 2 and v['ratTotal'] == 0)
    print('PROCESS_OK =', ok, flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
