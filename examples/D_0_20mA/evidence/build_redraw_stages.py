"""Generate step-by-step EDA CLI scripts from the D project's DRC-0 source primitives.

All component coordinates, rotations, net names and wire endpoints are taken from
raw_source_sch_primitives.json (read from the original online project). Only the
drawing ORDER is newly designed, so every frame is a real incremental draw.
"""
import json, os, collections, sys

BASE = os.path.dirname(os.path.abspath(__file__))
import sys, os
sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../tools')))
from d_readonly_source import require
PROJECT_ID = sys.argv[1] if len(sys.argv) > 1 else 'f7a1e9c0ffbc195c1682e2424cb9c5b5b41acc019e5ff5b6b9f7d1a9af9afd12'
PREFIX = sys.argv[2] if len(sys.argv) > 2 else ''
ID = dict(projectId=PROJECT_ID, schematicName='Schematic1', pageName='P1')
ID_BLOCK = ("const ID={projectId:'%s',schematicName:'Schematic1',pageName:'P1'};\n" % PROJECT_ID)

raw = json.load(open(str(require('raw_source_sch_primitives.json')), encoding='utf-8'))['value']
plan = json.load(open(os.path.join(BASE, '重画数据_原理图.json'), encoding='utf-8'))
parts = [c for c in raw['comps'] if c.get('componentType') == 'part']
flags = [c for c in raw['comps'] if c.get('componentType') == 'netflag']
wires = [w for w in raw['wires']
         if len(w.get('line') or []) >= 4
         and not (w['line'][0] == w['line'][2] and w['line'][1] == w['line'][3])]

# Assign every original part to a functional module using the designator plan.
# Duplicate designators (U4 multi-part) are consumed in original source order.
des2mod = collections.defaultdict(list)
for mod, group in plan['parts'].items():
    for p in group:
        des2mod[p['des']].append(mod)
plan['des2mod'] = dict(des2mod)
wanted = collections.Counter(p['des'] for grp in plan['parts'].values() for p in grp)
module_of = {}
used = collections.Counter()
for c in parts:
    des = c.get('designator') or ''
    if des in wanted:
        module_of[id(c)] = plan['des2mod'][des][used[des] % len(plan['des2mod'][des])]
        used[des] += 1
    else:
        module_of[id(c)] = 'A'

LIST_OF_MODULES = ['B', 'C', 'D', 'E', 'G', 'F', 'A']
MODULE_TITLE = {
    'B': 'TYPE-C接口', 'C': 'DC-DC升压电路 / LDO降压电路',
    'D': '功能按键 / 晶振电路', 'E': 'USB转串口 / OLED显示屏幕',
    'G': '分立器件电流输出电路', 'F': '集成芯片电流输出电路',
    'A': '电压采集 / ADC / M3螺丝孔',
}

def js(header, calls, name):
    src = ID_BLOCK + calls + (
        "\nawait eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000});\n"
        "return {stage:%s, ok:true};\n" % json.dumps(name, ensure_ascii=False))
    path = os.path.join(BASE, header)
    open(path, 'w', encoding='utf-8').write(src)
    return path

# cleanup: remove the three RTEST leftovers observed in P1.esch2
leftovers = ['31cb008fee1b85dc', 'f5d82ca89692e965', 'c1d9b0de588351a0']
cleanup = ""
for pid in leftovers:
    cleanup += ("await eda.sch_SourcePrimitiveComponent.remove({...ID,primitiveId:'%s'});\n" % pid)
js(PREFIX + 'stage_00_clean.js', cleanup, '00-clean')

# texts first: the original page already carries 14 functional-area headings
txt_calls = ""
for t in plan['texts']:
    o = dict(ID, text=t['text'], x=t['x'], y=t['y'])
    txt_calls += "await eda.sch_SourcePrimitiveText.add(%s);\n" % json.dumps(o, ensure_ascii=False)
js(PREFIX + 'stage_01_texts.js', txt_calls, '01-texts')

# components grouped by functional module
for i, mod in enumerate(LIST_OF_MODULES, start=2):
    calls = ""
    n = 0
    for c in parts:
        if module_of[id(c)] != mod:
            continue
        o = dict(ID,
                 libraryUuid=(c.get('component') or {}).get('libraryUuid'),
                 name=(c.get('component') or {}).get('name'),
                 x=c['x'], y=c['y'],
                 designator=c.get('designator') or '',
                 rotation=c.get('rotation') or 0,
                 mirror=bool(c.get('mirror')),
                 subPartName=c.get('subPartName'),
                 properties=c.get('otherProperty') or {})
        calls += "await eda.sch_SourcePrimitiveComponent.add(%s);\n" % json.dumps(o, ensure_ascii=False)
        n += 1
    js(PREFIX + 'stage_%02d_parts_%s.js' % (i, mod), calls, '%02d-parts-%s' % (i, mod))
    print('module', mod, MODULE_TITLE[mod], n)

# wires in two halves, all with their original net name
for k, subset in enumerate([wires[:len(wires)//2], wires[len(wires)//2:]], start=1):
    calls = ""
    for w in subset:
        o = dict(ID, line=w['line'], net=w.get('net') or '')
        calls += "await eda.sch_SourcePrimitiveWire.add(%s);\n" % json.dumps(o, ensure_ascii=False)
    js(PREFIX + 'stage_%02d_wires_%d.js' % (9 + k, k), calls, '%02d-wires-%d' % (9 + k, k))

# power / ground symbols with original coordinates and rotations
TYPE = {'GND': 'Ground', '+3V3': 'Power', '+12V': 'Power', 'VBUS': 'Power'}
# EDA accepts the enum VALUE string here, not the TS enum member name.
flag_calls = ""
for c in flags:
    o = dict(ID, type=TYPE.get(c['name'], 'POWER'), net=c.get('net') or c['name'],
             x=c['x'], y=c['y'], rotation=c.get('rotation') or 0,
             mirror=bool(c.get('mirror')))
    flag_calls += "await eda.sch_SourcePrimitiveComponent.addNetFlag(%s);\n" % json.dumps(o, ensure_ascii=False)
js(PREFIX + 'stage_12_flags.js', flag_calls, '12-flags')

open(os.path.join(BASE, 'draw_manifest.json'), 'w', encoding='utf-8').write(json.dumps({
    'parts': len(parts), 'flags': len(flags), 'wires': len(wires), 'texts': len(plan['texts']),
    'modules': {m: MODULE_TITLE[m] for m in LIST_OF_MODULES},
}, ensure_ascii=False, indent=2))
print('wrote stages; parts=%d flags=%d wires=%d texts=%d' % (len(parts), len(flags), len(wires), len(plan['texts'])))
