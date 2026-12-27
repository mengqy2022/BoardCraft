import json, collections, os
BASE = os.path.dirname(os.path.abspath(__file__))
import sys, os
sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../tools')))
from d_readonly_source import require
raw = json.load(open(str(require('raw_source_sch_primitives.json')), encoding='utf-8'))['value']
plan = json.load(open(os.path.join(BASE, '重画数据_原理图.json'), encoding='utf-8'))

parts = [c for c in raw['comps'] if c.get('componentType') == 'part']
flags = [c for c in raw['comps'] if c.get('componentType') == 'netflag']
print('parts', len(parts), 'flags', len(flags), 'wires', len(raw['wires']), 'attrs', len(raw['attrs']))

print('\nPART sample:')
for c in parts[:3]:
    print(json.dumps({k: c.get(k) for k in ('designator','name','x','y','rotation','mirror','subPartName','uniqueId','component','symbol','otherProperty')}, ensure_ascii=False)[:1800])
    print()

print('FLAG sample:')
for c in flags[:3]:
    print(json.dumps({k: c.get(k) for k in ('name','x','y','rotation','mirror','net','component','symbol','otherProperty')}, ensure_ascii=False)[:1200])
    print()

print('U4 parts:')
for c in parts:
    if c.get('designator') == 'U4':
        print(json.dumps({k: c.get(k) for k in ('designator','subPartName','x','y','name','uniqueId')}, ensure_ascii=False))

print('\nplan modules:', {k: [p['des'] for p in v] for k, v in plan['parts'].items()})

print('\nQ1 / U4 coordinates:')
for c in parts:
    if c.get('designator') in ('Q1', 'U4'):
        print(json.dumps({k: c.get(k) for k in ('designator','subPartName','x','y','rotation','mirror','component')}, ensure_ascii=False))

print('\nDEGENERATE wires:')
for w in raw['wires']:
    line = w.get('line') or []
    if len(line) >= 4 and line[0] == line[2] and line[1] == line[3]:
        print(json.dumps({'line': line, 'net': w.get('net'), 'id': w.get('primitiveId')}, ensure_ascii=False)[:300])

