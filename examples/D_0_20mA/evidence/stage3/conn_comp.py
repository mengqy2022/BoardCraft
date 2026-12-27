import json,sys
sys.stdout.reconfigure(encoding='utf-8')
import sys, os
sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools')))
from d_readonly_source import require
d=json.load(open('now7.json',encoding='utf-8'))
W=d['wires']
EPS=0.51
def on_seg(px,py,x1,y1,x2,y2):
    if abs(x1-x2)<EPS and abs(y1-y2)<EPS: return abs(px-x1)<=EPS and abs(py-y1)<=EPS
    if abs(y1-y2)<EPS: return abs(py-y1)<=EPS and min(x1,x2)-EPS<=px<=max(x1,x2)+EPS
    if abs(x1-x2)<EPS: return abs(px-x1)<=EPS and min(y1,y2)-EPS<=py<=max(y1,y2)+EPS
    dx,dy=x2-x1,y2-y1; L2=dx*dx+dy*dy
    if L2==0: return False
    t=((px-x1)*dx+(py-y1)*dy)/L2
    if t<-1e-6 or t>1+1e-6: return False
    return abs(x1+t*dx-px)<=EPS and abs(y1+t*dy-py)<=EPS
def pts(w):
    L=w['line']; return [(L[i],L[i+1]) for i in range(0,len(L)-1,2)]
def vtx_on(w,px,py):   # 点是否在折线上（含端点）
    p=pts(w); return any(on_seg(px,py,p[i][0],p[i][1],p[i+1][0],p[i+1][1]) for i in range(len(p)-1))
def connect(a,b):
    # 端点落在对方折线上 → 连通（T 型/端点相接）；仅交叉不连
    for x,y in pts(a):
        if vtx_on(b,x,y): return True
    for x,y in pts(b):
        if vtx_on(a,x,y): return True
    return False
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
        if connect(W[i],W[j]): uni(i,j)
FL=d['nets']  # 无用
import json as J
V=J.load(open(str(require('raw_source_sch_primitives.json')),encoding='utf-8'))['value']
FLAGS=[(f['name'],f['x'],f['y']) for f in V['comps'] if f.get('componentType')=='netflag']
def flags_of(group):
    out=set()
    for i in group:
        for x,y in pts(W[i]):
            for n,fx,fy in FLAGS:
                if abs(fx-x)<=EPS and abs(fy-y)<=EPS: out.add((n,x,y))
    return out
mine=[i for i,w in enumerate(W) if w['net']=='$1N69']
print('我的 $1N69 导线序号:',mine)
g=find(mine[0])
comp=[i for i in range(len(W)) if find(i)==g]
print('几何连通分量内导线数:',len(comp))
for i in comp:
    print('   net=%-10r %s'%(W[i]['net'],pts(W[i])))
print('分量内网络符号:',sorted(flags_of(comp)))
