# -*- coding: utf-8 -*-
"""2 层 A*（可换层布过孔），用于补 GND 连接"""
import json, math, heapq
from collections import defaultdict
C=json.load(open('cur_full2.json',encoding='utf-8'))
D=json.load(open('now9.json',encoding='utf-8'))
lines=D['lines']; vias=C['vias']; pads=C['pads']
CLR=4.0; CELL=60.0; STEP=5.0
def pad_rect(p):
    cx,cy=p['x'],p['y']; w,h=p['pw']/2.0,p['ph']/2.0; a=math.radians(p.get('rot') or 0)
    ca,sa=math.cos(a),math.sin(a)
    return [(cx+dx*ca-dy*sa, cy+dx*sa+dy*ca) for dx,dy in ((-w,-h),(w,-h),(w,h),(-w,h))]
by=defaultdict(lambda: defaultdict(list))
def add(layer,net,kind,g):
    if kind=='line': xs=[g[0],g[2]]; ys=[g[1],g[3]]
    elif kind=='via': xs=[g[0]-g[2],g[0]+g[2]]; ys=[g[1]-g[2],g[1]+g[2]]
    else: xs=[q[0] for q in g]; ys=[q[1] for q in g]
    for cx in range(int((min(xs)-1)//CELL),int((max(xs)+1)//CELL)+1):
        for cy in range(int((min(ys)-1)//CELL),int((max(ys)+1)//CELL)+1):
            by[layer][(cx,cy)].append((net,kind,g))
for l in lines: add(l['layer'],l['net'],'line',(l['sx'],l['sy'],l['ex'],l['ey'],l['w']/2.0))
for v in vias:
    for lay in (1,2): add(lay,v['net'],'via',(v['x'],v['y'],v['d']/2.0))
for p in pads:
    for lay in (1,2): add(lay,p['net'],'pad',pad_rect(p))
def near(x,y,layer,rad=130):
    out=[];c0=int((x-rad)//CELL);c1=int((x+rad)//CELL);d0=int((y-rad)//CELL);d1=int((y+rad)//CELL)
    for cx in range(c0,c1+1):
        for cy in range(d0,d1+1): out.extend(by[layer].get((cx,cy),[]))
    return out
def clearance(x,y,layer,net,half):
    best=1e9
    for onet,kind,g in near(x,y,layer):
        if onet==net: continue
        if kind=='line':
            sx,sy,ex,ey,oh=g;dx,dy=ex-sx,ey-sy;L2=dx*dx+dy*dy
            t=0 if L2==0 else max(0,min(1,((x-sx)*dx+(y-sy)*dy)/L2))
            dd=math.hypot(x-(sx+t*dx),y-(sy+t*dy))-oh
        elif kind=='via': dd=math.hypot(x-g[0],y-g[1])-g[2]
        else:
            pts=g;dm=1e9
            for i in range(len(pts)):
                ax,ay=pts[i];bx,by2=pts[(i+1)%len(pts)]
                dx,dy=bx-ax,by2-ay;L2=dx*dx+dy*dy
                t=0 if L2==0 else max(0,min(1,((x-ax)*dx+(y-ay)*dy)/L2))
                dm=min(dm,math.hypot(x-(ax+t*dx),y-(ay+t*dy)))
            dd=dm
        if dd<best: best=dd
    return best-half
def seg_ok(x1,y1,x2,y2,layer,net,half):
    n=max(2,int(math.hypot(x2-x1,y2-y1)/4)+1)
    for i in range(n+1):
        t=i/n
        if clearance(x1+(x2-x1)*t,y1+(y2-y1)*t,layer,net,half)<CLR: return False
    return True
def via_ok(x,y,net):
    for lay in (1,2):
        if clearance(x,y,lay,net,12.0)<CLR: return False
    return True
net='GND'; SX,SY,GX,GY=759.40,1590.00,786.70,1795.00
MARG=300
x0=min(SX,GX)-MARG; x1=max(SX,GX)+MARG; y0=min(SY,GY)-MARG; y1=max(SY,GY)+MARG
dirs=[(STEP,0),(-STEP,0),(0,STEP),(0,-STEP),(STEP,STEP),(STEP,-STEP),(-STEP,STEP),(-STEP,-STEP)]
for HW in (5.0,):
    start=(SX,SY,1); goal=(GX,GY,1)
    openh=[(0.0,start)]; came={}; gsc={start:0.0}; closed=set(); found=None
    while openh:
        _,cur=heapq.heappop(openh)
        if cur in closed: continue
        closed.add(cur)
        if abs(cur[0]-GX)<=STEP/2+0.5 and abs(cur[1]-GY)<=STEP/2+0.5 and cur[2]==1:
            found=[cur]
            while found[-1] in came: found.append(came[found[-1]])
            found.reverse(); break
        cx,cy,cl=cur
        # 换层
        for nl in (1,2):
            if nl==cl: continue
            if via_ok(cx,cy,net):
                nn=(cx,cy,nl); ng=gsc[cur]+30
                if ng<gsc.get(nn,1e18):
                    gsc[nn]=ng; came[nn]=cur; heapq.heappush(openh,(ng+math.hypot(cx-GX,cy-GY),nn))
        for dx,dy in dirs:
            nx,ny=cx+dx,cy+dy
            if not (x0<=nx<=x1 and y0<=ny<=y1): continue
            if dx and dy:
                if not seg_ok(cx,cy,cx+dx,cy,cl,net,HW): continue
                if not seg_ok(cx,cy,cx,cy+dy,cl,net,HW): continue
            if not seg_ok(cx,cy,nx,ny,cl,net,HW): continue
            nn=(nx,ny,cl); ng=gsc[cur]+math.hypot(dx,dy)
            if ng<gsc.get(nn,1e18):
                gsc[nn]=ng; came[nn]=cur; heapq.heappush(openh,(ng+math.hypot(nx-GX,ny-GY),nn))
    if found:
        # 压缩：连续同层同方向合并；记录换层点
        path=[]
        for st in found:
            if path and path[-1][2]==st[2]:
                path[-1][0]=st[0]; path[-1][1]=st[1]
            else:
                path.append([st[0],st[1],st[2]])
        # 二次压缩：保留方向变化点
        def turn(a,b,c):
            return abs((b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]))>1e-6
        cp=[path[0]]
        for i in range(1,len(path)-1):
            if path[i][2]!=path[i+1][2] or turn(path[i-1],path[i],path[i+1]): cp.append(path[i])
        cp.append(path[-1])
        path=cp
        # 精确端点
        path[0][0]=SX; path[0][1]=SY; path[-1][0]=GX; path[-1][1]=GY
        segs=[]; vias_need=[]
        for i in range(len(path)-1):
            a=path[i]; b=path[i+1]
            segs.append({'net':net,'layer':a[2],'x1':round(a[0],2),'y1':round(a[1],2),'x2':round(b[0],2),'y2':round(b[1],2),'w':HW*2})
            if a[2]!=b[2]:
                vias_need.append({'net':net,'x':round(b[0],2),'y':round(b[1],2),'h':12,'d':24})
        print('GND 2层补线 OK  段数=%d  过孔=%d'%(len(segs),len(vias_need)))
        for s in segs: print('   seg L%d (%.2f,%.2f)->(%.2f,%.2f) w=%s'%(s['layer'],s['x1'],s['y1'],s['x2'],s['y2'],s['w']))
        for v in vias_need: print('   via (%.2f,%.2f)'%(v['x'],v['y']))
        json.dump({'segs':segs,'vias':vias_need},open('route_gnd2.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
        break
else:
    print('失败')
