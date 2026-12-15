"""Run the staged schematic redraw in a clean project and capture one real screenshot per stage."""
import json, os, subprocess, base64, time

EV = os.path.dirname(os.path.abspath(__file__))
CLI = 'E:/Software/lceda-pro/lceda-pro.exe'
SESSION = '574e5039-8c17-4014-959b-6e514d93a256'
OLD_ID = 'f7a1e9c0ffbc195c1682e2424cb9c5b5b41acc019e5ff5b6b9f7d1a9af9afd12'
NEW_ID = '18f0fd54f8e40034654097982bd48f169308e7aa6a72b69a7fef488a76130461'
PAGE = '05f2663aee296c13'
FRAMES = os.path.join(EV, 'gif_frames')
os.makedirs(FRAMES, exist_ok=True)


def invoke(code=None, code_file=None, timeout=180000):
    cmd = [CLI, 'invoke', '--session', SESSION, '--timeout', str(timeout)]
    if code_file:
        cmd += ['--code-file', code_file]
    else:
        cmd += ['--code', code]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    lines = [l for l in p.stdout.splitlines() if l.startswith('{"ok"')]
    if not lines:
        raise RuntimeError('no JSON: ' + (p.stdout + p.stderr)[:500])
    return json.loads(lines[-1])


def save_frame(name):
    r = invoke(code_file=os.path.join(EV, 'capture.js'), timeout=60000)
    v = r.get('value') or {}
    if not v.get('data'):
        raise RuntimeError('capture failed: ' + str(r)[:300])
    path = os.path.join(FRAMES, name + '.png')
    open(path, 'wb').write(base64.b64decode(v['data']))
    return path


# open the target schematic page
invoke(code="const t=await eda.dmt_EditorControl.openDocument('%s');await eda.dmt_EditorControl.activateDocument(t);return t;" % PAGE)

manifest = []
manifest.append({'frame': '00_blank', 'action': '打开空白图页（含图框）', 'file': save_frame('00_blank')})

stages = [
    ('01_texts', '01_texts', '绘制 14 个功能分区标题'),
    ('02_parts_B', '02_parts_B', '放置 TYPE-C 接口电路'),
    ('03_parts_C', '03_parts_C', '放置 DC-DC / LDO 电源电路'),
    ('04_parts_D', '04_parts_D', '放置按键与晶振电路'),
    ('05_parts_E', '05_parts_E', '放置 USB 转串口 / OLED 电路'),
    ('06_parts_G', '06_parts_G', '放置分立器件电流输出电路'),
    ('07_parts_F', '07_parts_F', '放置集成芯片电流输出电路'),
    ('08_parts_A', '08_parts_A', '放置电压采集 / ADC / 螺丝孔'),
    ('09_wires_1', '10_wires_1', '绘制导线（前半）'),
    ('10_wires_2', '11_wires_2', '绘制导线（后半）'),
    ('11_flags', '12_flags', '放置电源与地网络符号'),
]
for name, stage, action in stages:
    r = invoke(code_file=os.path.join(EV, 'demo_stage_%s.js' % stage), timeout=300000)
    if not r.get('ok'):
        raise RuntimeError(stage + ' failed: ' + str(r)[:300])
    manifest.append({'frame': name, 'action': action, 'file': save_frame(name)})
    print(name, 'ok')

# consolidated fixups, adapted from the converged schematic
for src, dst, action in [
    ('fix_all_flags.js', 'demo_fix_flags.js', '网络符号避让与短导线重连'),
    ('fix_all_overlap_flags.js', 'demo_fix_overlap.js', '消除剩余引脚重叠'),
    ('fix_u4_nets.js', 'demo_fix_u4.js', '补齐 U4 多单元网名'),
]:
    s = open(os.path.join(EV, src), encoding='utf-8').read().replace(OLD_ID, NEW_ID)
    path = os.path.join(EV, dst)
    open(path, 'w', encoding='utf-8').write(s)
    r = invoke(code_file=path, timeout=300000)
    print(dst, r.get('ok'), str(r.get('value'))[:120])

# lost-net patch uses old netlist but targets are designator/pin based, reusable
s = open(os.path.join(EV, 'fix_lost_nets.js'), encoding='utf-8').read().replace(OLD_ID, NEW_ID)
path = os.path.join(EV, 'demo_fix_nets.js')
open(path, 'w', encoding='utf-8').write(s)
r = invoke(code_file=path, timeout=300000)
print('demo_fix_nets', r.get('ok'), str(r.get('value'))[:120])

manifest.append({'frame': '12_final', 'action': '网名修复后最终原理图', 'file': save_frame('12_final')})
json.dump(manifest, open(os.path.join(EV, 'gif_frames', 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('frames', len(manifest))
