# -*- coding: utf-8 -*-
import sys, json, math, heapq
sys.path.insert(0,'.')
from route_lib import Obs, lines, vias, pads
OBS=Obs()
RAT=json.load(open('ratlines.json',encoding='utf-8'))['items']
STEP=5.0; CLR=4.0

def find_ep(x,y):
    for v in vias:
        if math.hypot(x-v['x'],y-v['y'])<=v['d']/2.0+0.5: return ('via',v)
    for p in pads:
        if abs(x-p['x'])<=p['pw']/2+0.5 and abs(y-p['y'])<=p['ph']/2+0.5: return ('pad',p)
    return (None,None)

def astar(sx,sy,gx,gy,layer,net,half,margin=320):
    x0=max(min(sx,gx)-margin,0); x1=min(max(sx,gx)+margin,3800)
    y0=max(min(sy,gy)-margin,0); y1=min(max(sy,gy)+margin,2200)
    def inside(nx,ny): return x0<=nx<=x1 and y0<=ny<=y1
    start=(round(sx/STEP)*STEP, round(sy/STEP)*STEP)
    goal=(gx,gy)
    openh=[(0.0,start)]; came={}; gsc={start:0.0}; closed=set()
    dirs=[(STEP,0),(-STEP,0),(0,STEP),(0,-STEP),(STEP,STEP),(STEP,-STEP),(-STEP,STEP),(-STEP,-STEP)]
    while openh:
        _,cur=heapq.heappop(openh)
        if cur in closed: continue
        closed.add(cur)
        if abs(cur[0]-gx)<=STEP/2+0.5 and abs(cur[1]-gy)<=STEP/2+0.5:
            path=[cur]
            while path[-1] in came: path.append(came[path[-1]])
            path.reverse(); return path
        for dx,dy in dirs:
            nx,ny=cur[0]+dx,cur[1]+dy
            if not inside(nx,ny): continue
            if dx and dy:
                if not OBS.seg_clear(cur[0],cur[1],cur[0]+dx,cur[1],layer,net,half): continue
                if not OBS.seg_clear(cur[0],cur[1],cur[0],cur[1]+dy,layer,net,half): continue
            if not OBS.seg_clear(cur[0],cur[1],nx,ny,layer,net,half): continue
            ng=gsc[cur]+math.hypot(dx,dy)
            if ng<gsc.get((nx,ny),1e18):
                gsc[(nx,ny)]=ng; came[(nx,ny)]=cur
                heapq.heappush(openh,(ng+math.hypot(nx-gx,ny-gy),(nx,ny)))
    return None

def compress(path):
    comp=[path[0]]
    for i in range(1,len(path)-1):
        a=comp[-1]; b=path[i]; c=path[i+1]
        cr=(b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])
        if abs(cr)>1e-6: comp.append(b)
    comp.append(path[-1]); return comp

HARD=[4,5,15,16,21,22]
out=[]
for i in HARD:
    r=RAT[i]; net=r['net']
    sx,sy=r['start']['x'],r['start']['y']; gx,gy=r['end']['x'],r['end']['y']
    k1,p1=find_ep(sx,sy); k2,p2=find_ep(gx,gy)
    both_via = (k1=='via' and k2=='via')
    layers=[2,1] if both_via else [1,2]
    got=None
    for layer in layers:
        for half in (10.0,5.0):
            path=astar(sx,sy,gx,gy,layer,net,half)
            if path:
                got=(layer,half,compress(path)); break
            break
        if got: break
    out.append({'idx':i,'net':net,'start':[sx,sy],'end':[gx,gy],'layer':got[0] if got else None,
                'w':got[1]*2 if got else None,'path':[[round(p[0],2),round(p[1],2)] for p in got[2]] if got else None})
    print('#%d %s %s -> %s  层=%s 宽=%s  %s'%(i,net,
        (k1+':'+p1.get('des','')) if k1 else '?',(k2+':'+p2.get('des','')) if k2 else '?',
        got[0] if got else '-', got[1]*2 if got else '-',
        ('OK %d段'%len(got[2])) if got else 'FAIL'))
json.dump(out,open('route_plan_hard.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
