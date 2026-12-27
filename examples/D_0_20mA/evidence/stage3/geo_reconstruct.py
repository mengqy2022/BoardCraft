import json,sys
from collections import defaultdict
sys.stdout.reconfigure(encoding='utf-8')
import sys, os
sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools')))
from d_readonly_source import require
B='D:/workplace/workplace_Embedded/contest/BoardCraft/examples/D_0_20mA/evidence/'
V=json.load(open(str(require('raw_source_sch_primitives.json')),encoding='utf-8'))['value']
W=V['wires']
print('=== 原工程具名导线 (net 非空) ===')
for w in W:
    if w.get('net'):
        L=w['line']
        print(' %-9s %s'%(w['net'],[(L[i],L[i+1]) for i in range(0,len(L),2)]))

# ---- 用几何法重建原工程网表 ----
P=json.load(open(B+'stage3/sch_pins.json',encoding='utf-8'))   # 当前/原 同位置引脚
EPS=0.51
def on_seg(px,py,x1,y1,x2,y2):
    if abs(x1-x2)<EPS and abs(y1-y2)<EPS:
        return abs(px-x1)<=EPS and abs(py-y1)<=EPS
    if abs(y1-y2)<EPS: return abs(py-y1)<=EPS and min(x1,x2)-EPS<=px<=max(x1,x2)+EPS
    if abs(x1-x2)<EPS: return abs(px-x1)<=EPS and min(y1,y2)-EPS<=py<=max(y1,y2)+EPS
    dx,dy=x2-x1,y2-y1; L2=dx*dx+dy*dy
    if L2==0: return False
    t=((px-x1)*dx+(py-y1)*dy)/L2
    if t<-1e-6 or t>1+1e-6: return False
    return abs(x1+t*dx-px)<=EPS and abs(y1+t*dy-py)<=EPS
def wpts(w):
    L=w['line']; return [(L[i],L[i+1]) for i in range(0,len(L)-1,2)]
def w_on(w,px,py):
    p=wpts(w)
    return any(on_seg(px,py,p[i][0],p[i][1],p[i+1][0],p[i+1][1]) for i in range(len(p)-1))
def w_touch(w,qx,qy):
    p=wpts(w)
    return any(on_seg(qx,qy,p[i][0],p[i][1],p[i+1][0],p[i+1][1]) for i in range(len(p)-1)) or \
           any(on_seg(p[i][0],p[i][1],qx,qy,p[i+1][0],p[i+1][1]) for i in range(len(p)-1))

flags=[f for f in P['flags']]
parts=P['parts']
# 并查集
par=list(range(len(W)))
def find(a):
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
def uni(a,b):
    ra,rb=find(a),find(b)
    if ra!=rb: par[ra]=rb
for i in range(len(W)):
    for j in range(i+1,len(W)):
        pi,pj=wpts(W[i]),wpts(W[j])
        for (ax,ay) in pi:
            if w_touch(W[j],ax,ay): uni(i,j); break
        else: continue
        break
def group(i): return find(i)
# 组 -> 名称：具名导线优先，否则 flag 名，否则自动
names={}
for i,w in enumerate(W):
    if w.get('net'):
        g=group(i); names.setdefault(g,set()).add(w['net'])
flagsat=defaultdict(set)
for i,w in enumerate(W):
    for (ax,ay) in wpts(w):
        for f in flags:
            if abs(f['x']-ax)<=EPS and abs(f['y']-ay)<=EPS: flagsat[group(i)].add(f['name'])
net=defaultdict(list)
for p in parts:
    for pin in p['pins']:
        hits=[i for i,w in enumerate(W) if w_on(w,pin['x'],pin['y'])]
        if not hits: continue
        gs=set(group(i) for i in hits)
        g=gs.pop()
        for h in hits: uni(h,g)
        n=None
        if names.get(g): n=sorted(names[g])[0]
        elif flagsat.get(g): n=sorted(flagsat[g])[0]
        else: n='$AUTO%d'%g
        net[n].append(p['des']+'.'+pin['pin'])
print()
print('=== 几何法重建的网络数:',len(net))
for n,v in sorted(net.items(), key=lambda kv:-len(kv[1]))[:12]:
    print('  %-10s %d  %s'%(n,len(v),sorted(v)[:6]))
json.dump({k:sorted(v) for k,v in net.items()},open(B+'stage3/geo_nets_orig.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
