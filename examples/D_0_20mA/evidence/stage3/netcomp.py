import json, math
from collections import defaultdict
D=json.load(open('cur_full2.json',encoding='utf-8'))
L=D['lines']; V=D['vias']; P=D['pads']

class UF:
    def __init__(s): s.p={}
    def find(s,x):
        s.p.setdefault(x,x)
        while s.p[x]!=x: s.p[x]=s.p[s.p[x]]; x=s.p[x]
        return x
    def union(s,a,b):
        ra,rb=s.find(a),s.find(b)
        if ra!=rb: s.p[ra]=rb

def in_pad(px,py,pad):
    r=math.hypot(pad['pw'],pad['ph'])/2.0
    return math.hypot(px-pad['x'],py-pad['y'])<=r

def seg_closest(x,y,sx,sy,ex,ey):
    dx,dy=ex-sx,ey-sy; L2=dx*dx+dy*dy
    t=0 if L2==0 else max(0,min(1,((x-sx)*dx+(y-sy)*dy)/L2))
    return math.hypot(x-(sx+t*dx), y-(sy+t*dy))

nets=defaultdict(lambda: {'L':[], 'V':[], 'P':[]})
for l in L: nets[l['net']]['L'].append(l)
for v in V: nets[l['net'] if False else v['net']]['V'].append(v)
for p in P: nets[p['net']]['P'].append(p)

report={}
for net,d in nets.items():
    if not net: continue
    uf=UF()
    for l in d['L']: uf.find('L'+l['id'])
    for v in d['V']: uf.find('V'+v['id'])
    for p in d['P']: uf.find('P%s.%s'%(p['des'],p['pad']))
    for l in d['L']:
        key='L'+l['id']
        for (px,py) in ((l['sx'],l['sy']),(l['ex'],l['ey'])):
            for p in d['P']:
                if p['layer']==l['layer'] and in_pad(px,py,p): uf.union(key,'P%s.%s'%(p['des'],p['pad']))
            for v in d['V']:
                if math.hypot(px-v['x'],py-v['y'])<=v['d']/2.0: uf.union(key,'V'+v['id'])
            for l2 in d['L']:
                if l2['id']==l['id'] or l2['layer']!=l['layer']: continue
                tol=(l['w']+l2['w'])/2.0
                hit=any(math.hypot(px-qx,py-qy)<=tol for (qx,qy) in ((l2['sx'],l2['sy']),(l2['ex'],l2['ey'])))
                if not hit:
                    hit = seg_closest(px,py,l2['sx'],l2['sy'],l2['ex'],l2['ey'])<=tol
                if hit: uf.union(key,'L'+l2['id'])
    comp=defaultdict(list)
    for l in d['L']: comp[uf.find('L'+l['id'])].append('L'+l['id'])
    for v in d['V']: comp[uf.find('V'+v['id'])].append('V'+v['id'])
    for p in d['P']: comp[uf.find('P%s.%s'%(p['des'],p['pad']))].append('P%s.%s'%(p['des'],p['pad']))
    if len(comp)>1:
        report[net]=sorted([[len(v),sorted(v)] for v in comp.values()], reverse=True)
print('=== 存在多连通分量的网络 ===')
for net,comps in sorted(report.items(), key=lambda kv:-len(kv[1])):
    print('### %s : %d 个分量'%(net,len(comps)))
    for n,members in comps:
        pads=[m for m in members if m.startswith('P')]
        print('    [%2d] 焊盘%2d: %s'%(n,len(pads),', '.join(pads) if pads else '(无焊盘)'))
json.dump(report,open('netcomp.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
