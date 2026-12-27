import json,sys
sys.stdout.reconfigure(encoding='utf-8')
import sys, os
sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools')))
from d_readonly_source import require
V=json.load(open(str(require('raw_source_sch_primitives.json')),encoding='utf-8'))['value']
W=V['wires']
print('原工程导线数:',len(W))
print('样例:',json.dumps(W[0],ensure_ascii=False)[:300])

EPS=0.51
def on_seg(px,py,x1,y1,x2,y2):
    if abs(x1-x2)<EPS and abs(y1-y2)<EPS:
        return abs(px-x1)<=EPS and abs(py-y1)<=EPS
    if abs(y1-y2)<EPS: return abs(py-y1)<=EPS and min(x1,x2)-EPS<=px<=max(x1,x2)+EPS
    if abs(x1-x2)<EPS: return abs(px-x1)<=EPS and min(y1,y2)-EPS<=py<=max(y1,y2)+EPS
    dx,dy=x2-x1,y2-y1; L2=dx*dx+dy*dy
    if L2==0: return abs(px-x1)<=EPS and abs(py-y1)<=EPS
    t=((px-x1)*dx+(py-y1)*dy)/L2
    if t<-1e-6 or t>1+1e-6: return False
    cx,cy=x1+t*dx,y1+t*dy
    return abs(cx-px)<=EPS and abs(cy-py)<=EPS
def wpts(w):
    L=w.get('line') or []
    return [(L[i],L[i+1]) for i in range(0,len(L)-1,2)]
def contains(w,px,py):
    p=wpts(w)
    return any(on_seg(px,py,p[i][0],p[i][1],p[i+1][0],p[i+1][1]) for i in range(len(p)-1))

TARGETS={'D1.2':(380,780),'L1.2':(365,780),'U1.3':(310,730),'C1.2':(235,780),'C5.2':(255,630),'U1.5':(380,740),
         'Q1.3':(1035,735),'R8.2':(990,685),'R9.2':(1035,715),'U1.1':(310,750),'U1.4':(380,730),'L1.1':(325,780),'D1.1':(420,780)}
for lab,(px,py) in TARGETS.items():
    hits=[w for w in W if contains(w,px,py)]
    print('\n### %s @(%g,%g) 命中 %d 条'%(lab,px,py,len(hits)))
    for w in hits:
        print('   net=%r line=%s'%(w.get('net'),wpts(w)))
