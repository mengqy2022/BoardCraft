import json,sys
from collections import defaultdict
sys.stdout.reconfigure(encoding='utf-8')
d=json.load(open('current_nets.json',encoding='utf-8'))
def key(p): return (round(p[0],3),round(p[1],3))
occ=defaultdict(list)
for i,w in enumerate(d['wires']):
    for p in w['pts']:
        occ[key(p)].append((i,w['net'],w['id']))
flags=d['flags']

def show(pt,label,depth=0):
    k=key(pt)
    print('%s%s  net='%( '  '*depth, label), )
    for (i,net,wid) in occ.get(k,[]):
        print('%s   wire#%d net=%r pts=%s'%( '  '*depth,i,net,d['wires'][i]['pts']))
    for f in flags:
        if key((f['x'],f['y']))==k:
            print('%s   FLAG %s @%s'%( '  '*depth,f['name'],k))

def walk(pt,seen,depth=0,maxd=3):
    if depth>maxd: return
    k=key(pt)
    for (i,net,wid) in list(occ.get(k,[])):
        if i in seen: continue
        seen.add(i)
        print('%s  -> wire#%d net=%r pts=%s'%('  '*depth,i,net,d['wires'][i]['pts']))
        for p in d['wires'][i]['pts']:
            walk(p,seen,depth+1,maxd)

for pt,lab in [((1045,735),'Q1.3线尾端'),((1045,715),'R9.2线尾端'),((1000,685),'R8.2线尾端')]:
    print('=== %s ==='%lab); show(pt,lab); walk(pt,set()); print()

print('=== 所有网络符号（按名字分组，含坐标）===')
byname=defaultdict(list)
for f in flags: byname[f['name']].append((f['x'],f['y'],f.get('rot')))
for n,v in sorted(byname.items()): print(' ',n,len(v),v)
