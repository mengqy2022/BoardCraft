# -*- coding: utf-8 -*-
"""PCB 几何工具：空间哈希索引 + 间距检查"""
import json, math
from collections import defaultdict

D=json.load(open('cur_full2.json',encoding='utf-8'))
lines=D['lines']; vias=D['vias']; pads=D['pads']
CLR=4.0
CELL=60.0

def pad_rect(p):
    cx,cy=p['x'],p['y']; w,h=p['pw']/2.0,p['ph']/2.0; a=math.radians(p.get('rot') or 0)
    ca,sa=math.cos(a),math.sin(a)
    return [(cx+dx*ca-dy*sa, cy+dx*sa+dy*ca) for dx,dy in ((-w,-h),(w,-h),(w,h),(-w,h))]

class Obs:
    def __init__(self):
        self.by_layer=defaultdict(lambda: defaultdict(list))  # layer -> cell -> list
        self.all=defaultdict(list)
        for l in lines:
            self._add(l['layer'],l['net'],'line',(l['sx'],l['sy'],l['ex'],l['ey'],l['w']/2.0))
        for v in vias:
            for lay in (1,2): self._add(lay,v['net'],'via',(v['x'],v['y'],v['d']/2.0))
        for p in pads:
            for lay in (1,2): self._add(lay,p['net'],'pad',pad_rect(p))
    def _add(self,layer,net,kind,g):
        xs=[];ys=[]
        if kind=='line': xs=[g[0],g[2]]; ys=[g[1],g[3]]
        elif kind=='via': xs=[g[0]-g[2],g[0]+g[2]]; ys=[g[1]-g[2],g[1]+g[2]]
        else: xs=[q[0] for q in g]; ys=[q[1] for q in g]
        x0,x1=min(xs)-1,max(xs)+1; y0,y1=min(ys)-1,max(ys)+1
        for cx in range(int(x0//CELL), int(x1//CELL)+1):
            for cy in range(int(y0//CELL), int(y1//CELL)+1):
                self.by_layer[layer][(cx,cy)].append((net,kind,g))
    def near(self,x,y,layer,rad):
        out=[]
        c0=(int((x-rad)//CELL),int((y-rad)//CELL)); c1=(int((x+rad)//CELL),int((y+rad)//CELL))
        for cx in range(c0[0],c1[0]+1):
            for cy in range(c0[1],c1[1]+1):
                out.extend(self.by_layer[layer].get((cx,cy),[]))
        return out
    def clearance(self,x,y,layer,net,half):
        """到异网铜箔边缘的最小间距（>=CLR 为安全）"""
        best=1e9
        for onet,kind,g in self.near(x,y,layer,120):
            if onet==net: continue
            if kind=='line':
                sx,sy,ex,ey,oh=g
                dx,dy=ex-sx,ey-sy; L2=dx*dx+dy*dy
                t=0 if L2==0 else max(0,min(1,((x-sx)*dx+(y-sy)*dy)/L2))
                d=math.hypot(x-(sx+t*dx),y-(sy+t*dy))-oh
            elif kind=='via':
                d=math.hypot(x-g[0],y-g[1])-g[2]
            else:
                pts=g; dmin=1e9
                for i in range(len(pts)):
                    ax,ay=pts[i]; bx,by=pts[(i+1)%len(pts)]
                    dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy
                    t=0 if L2==0 else max(0,min(1,((x-ax)*dx+(y-ay)*dy)/L2))
                    dmin=min(dmin,math.hypot(x-(ax+t*dx),y-(ay+t*dy)))
                d=dmin
            if d<best: best=d
        return best-half
    def seg_clear(self,x1,y1,x2,y2,layer,net,half,clr=CLR):
        n=max(2,int(math.hypot(x2-x1,y2-y1)/4)+1)
        for i in range(n+1):
            t=i/n; x=x1+(x2-x1)*t; y=y1+(y2-y1)*t
            if self.clearance(x,y,layer,net,half)<clr: return False
        return True
    def blockers(self,x1,y1,x2,y2,layer,net,half,clr=CLR):
        """返回阻塞该段的一个障碍描述"""
        n=max(2,int(math.hypot(x2-x1,y2-y1)/4)+1)
        for i in range(n+1):
            t=i/n; x=x1+(x2-x1)*t; y=y1+(y2-y1)*t
            for onet,kind,g in self.near(x,y,layer,120):
                if onet==net: continue
                if kind=='line':
                    sx,sy,ex,ey,oh=g
                    dx,dy=ex-sx,ey-sy; L2=dx*dx+dy*dy
                    tt=0 if L2==0 else max(0,min(1,((x-sx)*dx+(y-sy)*dy)/L2))
                    d=math.hypot(x-(sx+tt*dx),y-(sy+tt*dy))-oh
                elif kind=='via':
                    d=math.hypot(x-g[0],y-g[1])-g[2]
                else:
                    pts=g; dmin=1e9
                    for i2 in range(len(pts)):
                        ax,ay=pts[i2]; bx,by=pts[(i2+1)%len(pts)]
                        dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy
                        tt=0 if L2==0 else max(0,min(1,((x-ax)*dx+(y-ay)*dy)/L2))
                        dmin=min(dmin,math.hypot(x-(ax+tt*dx),y-(ay+tt*dy)))
                    d=dmin
                if d-half<clr:
                    return '%s/%s@(%.1f,%.1f) 净距%.2f'%(onet,kind,x,y,d-half)
        return None
