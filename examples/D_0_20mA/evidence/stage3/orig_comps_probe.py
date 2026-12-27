import json,sys
from collections import Counter
sys.stdout.reconfigure(encoding='utf-8')
import sys, os
sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools')))
from d_readonly_source import require
V=json.load(open(str(require('raw_source_sch_primitives.json')),encoding='utf-8'))['value']
C=V['comps']
print('原工程组件数:',len(C))
print('类型分布:',dict(Counter(c.get('componentType') for c in C)))
# U1 / C1 / C5 / D1 / L1 的引脚
for des in ['U1','C1','C5','D1','L1','Q1','R8','R9','R3','R4']:
    m=[c for c in C if (c.get('designator') or c.get('name'))==des]
    if not m:
        print(' ',des,'未找到'); continue
    c=m[0]
    sym=c.get('symbol') or {}
    print(' %s @(%s,%s) rot=%s mirror=%s'%(des,c.get('x'),c.get('y'),c.get('rotation'),c.get('mirror')))
    pins=c.get('pins') or (c.get('component') or {}).get('pins')
    if pins:
        for p in pins:
            if isinstance(p,dict):
                print('    pin %s @(%s,%s)'%(p.get('pinNumber') or p.get('number'),p.get('x'),p.get('y')))
    else:
        print('    无 pins 字段, keys=',list(c.keys()))
