import json,sys
sys.stdout.reconfigure(encoding='utf-8')
import sys, os
sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools')))
from d_readonly_source import require
B='D:/workplace/workplace_Embedded/contest/BoardCraft/examples/D_0_20mA/evidence/'
V=json.load(open(str(require('raw_source_sch_primitives.json')),encoding='utf-8'))['value']
NOW=json.load(open(B+'stage3/parts_now.json',encoding='utf-8'))
orig={c['designator']:c for c in V['comps'] if c.get('componentType')=='part'}
now={p['des']:p for p in NOW}
print('原 parts %d / 现 parts %d'%(len(orig),len(now)))
print('仅原:',sorted(set(orig)-set(now)))
print('仅现:',sorted(set(now)-set(orig)))
print()
print('=== 符号/器件/位置差异 ===')
diffs=[]
for des in sorted(set(orig)&set(now)):
    o,n=orig[des],now[des]
    d={}
    if o.get('symbol',{}).get('uuid')!=n.get('symUuid'): d['symbol']=(o.get('symbol',{}).get('name'),o.get('symbol',{}).get('uuid'),n.get('symName'),n.get('symUuid'))
    if (o.get('component') or {}).get('name')!=n.get('compName'): d['comp']=((o.get('component') or {}).get('name'),n.get('compName'))
    if (o.get('footprint') or {}).get('name')!=n.get('fpName'): d['fp']=((o.get('footprint') or {}).get('name'),n.get('fpName'))
    if abs((o.get('x') or 0)-(n.get('x') or 0))>0.5 or abs((o.get('y') or 0)-(n.get('y') or 0))>0.5: d['pos']=((o.get('x'),o.get('y')),(n.get('x'),n.get('y')))
    if (o.get('rotation') or 0)!=(n.get('rotation') or 0): d['rot']=((o.get('rotation')),(n.get('rotation')))
    if bool(o.get('mirror'))!=bool(n.get('mirror')): d['mirror']=((o.get('mirror')),(n.get('mirror')))
    if d: diffs.append((des,d))
print('差异器件数:',len(diffs))
for des,d in diffs:
    print(' ',des,json.dumps(d,ensure_ascii=False))
