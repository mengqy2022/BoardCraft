# -*- coding: utf-8 -*-
"""为 23 条飞线规划补线路径（A* 网格寻路，避让异网铜箔，间距 4mil）"""
import json, math, heapq
from collections import defaultdict

D=json.load(open('cur_full2.json',encoding='utf-8'))
RAT=json.load(open('ratlines.json',encoding='utf-8'))['items']
CLR=4.0          # clearance (mil)
STEP=5.0         # 网格步长 (mil)
W=20.0           # 新走线宽度 (mil)

lines=D['lines']; vias=D['vias']; pads=D['pads']

def pad_rect(p):
    cx,cy=p['x'],p['y']; w,h=p['pw']/2.0,p['ph']/2.0; a=math.radians(p.get('rot') or 0)
    ca,sa=math.cos(a),math.sin(a)
    pts=[]
    for dx,dy in ((-w,-h),(w,-h),(w,h),(-w,h)):
        pts.append((cx+dx*ca-dy*sa, cy+dx*sa+dy*ca))
    return pts

# 障碍：按层
obs=defaultdict(list)   # layer -> list of (net, kind, geom)
for l in lines:
    obs[l['layer']].append((l['net'],'line',(l['sx'],l['sy'],l['ex'],l['ey'],l['w']/2.0)))
for v in vias:
    obs[1].append((v['net'],'via',(v['x'],v['y'],v['d']/2.0)))
    obs[2].append((v['net'],'via',(v['x'],v['y'],v['d']/2.0)))
for p in pads:
    for lay in (1,2):
        obs[lay].append((p['net'],'pad',pad_rect(p)))

def dist_to_obs(x,y,layer,net,half):
    """返回到异网铜箔边缘的最小距离（>=0 表示安全）"""
    best=1e9
    for onet,kind,g in obs[layer]:
        if onet==net: continue
        if kind=='line':
            sx,sy,ex,ey,oh=g
            dx,dy=ex-sx,ey-sy; L2=dx*dx+dy*dy
            t=0 if L2==0 else max(0,min(1,((x-sx)*dx+(y-sy)*dy)/L2))
            d=math.hypot(x-(sx+t*dx), y-(sy+t*dy)) - oh
        elif kind=='via':
            d=math.hypot(x-g[0],y-g[1]) - g[2]
        else:
            pts=g; dmin=1e9
            for i in range(len(pts)):
                ax,ay=pts[i]; bx,by=pts[(i+1)%len(pts)]
                dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy
                t=0 if L2==0 else max(0,min(1,((x-ax)*dx+(y-ay)*dy)/L2))
                dmin=min(dmin, math.hypot(x-(ax+t*dx), y-(ay+t*dy)))
            d=dmin
        if d<best: best=d
    return best - half

def pad_contains(x,y,p,margin=0):
    pts=pad_rect(p)
    # 射线法 + 边距
    inside=False; n=len(pts)
    for i in range(n):
        ax,ay=pts[i]; bx,by=pts[(i+1)%n]
        if (ay>y)!=(by>y):
            xin=ax+(y-ay)*(bx-ax)/(by-ay)
            if x<xin: inside=not inside
    if not inside: return False
    # 边距
    for i in range(n):
        ax,ay=pts[i]; bx,by=pts[(i+1)%n]
        dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy
        t=0 if L2==0 else max(0,min(1,((x-ax)*dx+(y-ay)*dy)/L2))
        if math.hypot(x-(ax+t*dx), y-(ay+t*dy))<margin: return False
    return True

def seg_clear(x1,y1,x2,y2,layer,net,half):
    """线段采样检查"""
    n=max(2,int(math.hypot(x2-x1,y2-y1)/3)+1)
    for i in range(n+1):
        t=i/n
        x=x1+(x2-x1)*t; y=y1+(y2-y1)*t
        if dist_to_obs(x,y,layer,net,half) < CLR: return False
    return True

def find_endpoints(r):
    """把飞线端点映射到图元"""
    out=[]
    for side in ('start','end'):
        x,y=r[side]['x'],r[side]['y']
        hit=None
        for v in vias:
            if math.hypot(x-v['x'],y-v['y'])<=v['d']/2.0+0.5: hit=('via',v); break
        if hit is None:
            for p in pads:
                if abs(x-p['x'])<=p['pw']/2+0.5 and abs(y-p['y'])<=p['ph']/2+0.5:
                    hit=('pad',p); break
        out.append(hit)
    return out

def astar(start, goal, layer, net, half, blocked):
    """8 方向 A*，障碍为 blocked 集合(网格量化)"""
    def key(p): return (round(p[0]/STEP), round(p[1]/STEP))
    sx,sy=start; gx,gy=goal
    openh=[(0.0,0.0,(sx,sy))]
    came={}; gscore={(sx,sy):0.0}; closed=set()
    def h(p): return math.hypot(p[0]-gx,p[1]-gy)
    dirs=[(STEP,0),(-STEP,0),(0,STEP),(0,-STEP),(STEP,STEP),(STEP,-STEP),(-STEP,STEP),(-STEP,-STEP)]
    while openh:
        _,cost,cur=heapq.heappop(openh)
        if cur in closed: continue
        closed.add(cur)
        if abs(cur[0]-gx)<=STEP/2+0.1 and abs(cur[1]-gy)<=STEP/2+0.1:
            path=[cur]
            while path[-1] in came: path.append(came[path[-1]])
            path.reverse(); return path
        for dx,dy in dirs:
            nx,ny=cur[0]+dx,cur[1]+dy
            if (nx,ny) in blocked: continue
            # 对角需检查两正交邻点
            if dx and dy:
                if ((cur[0]+dx,cur[1]) in blocked) or ((cur[0],cur[1]+dy) in blocked): continue
            if not seg_clear(cur[0],cur[1],nx,ny,layer,net,half): continue
            ng=cost+math.hypot(dx,dy)
            if ng < gscore.get((nx,ny),1e18):
                gscore[(nx,ny)]=ng; came[(nx,ny)]=cur
                heapq.heappush(openh,(ng+h((nx,ny)),ng,(nx,ny)))
    return None

results=[]
for r in RAT:
    net=r['net']
    ends=find_endpoints(r)
    sx,sy=r['start']['x'],r['start']['y']; gx,gy=r['end']['x'],r['end']['y']
    entry={'net':net,'start':[round(sx,2),round(sy,2)],'end':[round(gx,2),round(gy,2)],
           'len':r['length'],'startObj':(ends[0][0]+':'+ (ends[0][1].get('des','') if ends[0][0]=='pad' else ends[0][1]['id'][:8]) if ends[0] else '?'),
           'endObj':(ends[1][0]+':'+ (ends[1][1].get('des','') if ends[1][0]=='pad' else ends[1][1]['id'][:8]) if ends[1] else '?')}
    # 选层：若任一端为 pad(顶层) -> layer1
    layer=1
    if ends[0] and ends[0][0]=='pad' and ends[0][1]['layer']==2: layer=2
    if ends[1] and ends[1][0]=='pad' and ends[1][1]['layer']==2: layer=2
    half=W/2.0
    # 起点若为 pad，落在 pad 内可作为起点（不算障碍因同网络）
    path=None
    # 先试直接直连（正交 L 形两方向）
    cands=[]
    for mid in [(sx,gy),(gx,sy)]:
        cands.append([(sx,sy),mid,(gx,gy)])
    cands.append([(sx,sy),(gx,gy)])
    for c in cands:
        ok=True
        for i in range(len(c)-1):
            if not seg_clear(c[i][0],c[i][1],c[i+1][0],c[i+1][1],layer,net,half): ok=False;break
        if ok: path=c; break
    if path is None:
        # A*
        blocked=set()
        # 粗网格化障碍
        for onet,kind,g in obs[layer]:
            if onet==net: continue
            if kind=='line':
                sxg,syg,exg,eyg,oh=g
                for tt in range(0,41):
                    u=tt/40.0
                    px=sxg+(exg-sxg)*u; py=syg+(eyg-syg)*u
                    blocked.add((round(px/STEP),round(py/STEP)))
                    for rr in range(1,4):
                        blocked.add((round(px/STEP)+rr,round(py/STEP)))
                        blocked.add((round(px/STEP)-rr,round(py/STEP)))
                        blocked.add((round(px/STEP),round(py/STEP)+rr))
                        blocked.add((round(px/STEP),round(py/STEP)-rr))
            elif kind=='via':
                for rr in range(0,4):
                    for a in range(0,16):
                        blocked.add((round(g[0]/STEP)+rr*round(math.cos(a*math.pi/8)),round(g[1]/STEP)+rr*round(math.sin(a*math.pi/8))))
            else:
                pts=g; cx=sum(p[0] for p in pts)/4; cy=sum(p[1] for p in pts)/4
                R=max(math.hypot(p[0]-cx,p[1]-cy) for p in pts)
                for rr in range(0,int(R/STEP)+3):
                    for a in range(0,24):
                        blocked.add((round((cx+rr*STEP*math.cos(a*math.pi/12))/STEP),round((cy+rr*STEP*math.sin(a*math.pi/12))/STEP)))
        path=astar((sx,sy),(gx,gy),layer,net,half,blocked)
        if path:
            # 压缩路径（去除共线中间点）
            comp=[path[0]]
            for i in range(1,len(path)-1):
                a=comp[-1]; b=path[i]; c=path[i+1]
                cr=(b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])
                if abs(cr)>1e-6: comp.append(b)
            comp.append(path[-1]); path=comp
    entry['layer']=layer
    entry['path']=[[round(p[0],2),round(p[1],2)] for p in path] if path else None
    results.append(entry)

json.dump(results,open('route_plan.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
ok=sum(1 for e in results if e['path'])
print('飞线 %d 条，已规划 %d 条，失败 %d 条'%(len(results),ok,len(results)-ok))
for e in results:
    print('  %-6s %-10s L%d  %-22s -> %-22s %s'%(e['net'],e['len'],e['layer'],e['startObj'],e['endObj'],'OK %d段'%len(e['path']) if e['path'] else 'FAIL'))
