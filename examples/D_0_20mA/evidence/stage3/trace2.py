import json,sys
from collections import defaultdict
sys.stdout.reconfigure(encoding='utf-8')
d=json.load(open('current_nets.json',encoding='utf-8'))
EPS=0.51
def on_seg(px,py,x1,y1,x2,y2):
    if abs(x1-x2)<EPS and abs(y1-y2)<EPS:
        return abs(px-x1)<=EPS and abs(py-y1)<=EPS
    if abs(y1-y2)<EPS:
        return abs(py-y1)<=EPS and min(x1,x2)-EPS<=px<=max(x1,x2)+EPS
    if abs(x1-x2)<EPS:
        return abs(px-x1)<=EPS and min(y1,y2)-EPS<=py<=max(y1,y2)+EPS
    # 斜线：投影
    dx,dy=x2-x1,y2-y1
    L2=dx*dx+dy*dy
    t=((px-x1)*dx+(py-y1)*dy)/L2
    if t<-1e-6 or t>1+1e-6: return False
    cx,cy=x1+t*dx,y1+t*dy
    return abs(cx-px)<=EPS and abs(cy-py)<=EPS
def wire_contains(w,px,py):
    pts=w['pts']
    for i in range(len(pts)-1):
        if on_seg(px,py,pts[i][0],pts[i][1],pts[i+1][0],pts[i+1][1]): return True
    return False
def touching(px,py):
    out=[]
    for i,w in enumerate(d['wires']):
        if wire_contains(w,px,py): out.append((i,w['net']))
    return out
def flags_at(px,py):
    return [(f['name'],f['x'],f['y'],f.get('rot')) for f in d['flags'] if abs(f['x']-px)<=EPS and abs(f['y']-py)<=EPS]

# 构建连通图：wire 之间若共享点则相连
def conn(px,py,label):
    print('=== %s (%.0f,%.0f) ==='%(label,px,py))
    tw=set(i for i,_ in touching(px,py))
    fl=flags_at(px,py)
    print('  flags:',fl)
    print('  wires:',[(i,d['wires'][i]['net']) for i in sorted(tw)])
    # 洪泛
    seen=set(tw); stack=list(tw)
    nets=set(d['wires'][i]['net'] for i in tw)
    while stack:
        i=stack.pop(); w=d['wires'][i]
        for p in w['pts']:
            for (j,_) in touching(p[0],p[1]):
                if j not in seen:
                    seen.add(j); stack.append(j)
                    nets.add(d['wires'][j]['net'])
            for f in flags_at(p[0],p[1]):
                nets.add('FLAG:'+f[0])
    print('  连通导线数=%d 涉及网络=%s'%(len(seen),sorted(nets)))
    return seen,nets

for pt,lab in [((1000,685),'R8.2线尾'),((1045,715),'R9.2线尾'),((1045,735),'Q1.3线尾'),((1035,675),'R9.1'),((950,685),'R8.1'),((1015,755),'Q1.1'),((1045,775),'Q1.2/+12V')]:
    conn(pt[0],pt[1],lab); print()

# Q1.3 在当前网表里的归属
nets=json.load(open('current_nets.json',encoding='utf-8'))['nets']
for k,v in nets.items():
    if any('Q1.3'==x for x in v): print('Q1.3 属于网:',k,v)
    if any(x in ('R8.2','R9.2') for x in v): print(k,'含 R8.2/R9.2 ->',v if len(v)<8 else str(len(v))+'个成员')
