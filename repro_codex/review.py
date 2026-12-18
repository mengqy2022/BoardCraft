from native import *
from d_fix import fixed
import re,math,tempfile,itertools,heapq
sys.path.insert(0,str(Path(tempfile.gettempdir())/'BoardCraftGeometry'))
sys.path.insert(0,str(root/'tests'))
sys.path.insert(0,str(root.parent.parent/'engineering/tools'))
import route_rules,check_pcb_stage
from shapely import Point,LineString,Polygon,box,STRtree
from shapely.affinity import rotate,translate,scale
def load(p):return json.loads(p.read_text('utf-8-sig'))
def live(b):
 sc=documents(b.page);pc=documents(b.pcb);b.s=sc[-1][1];b.p=pc[-1][1]
 b.lib.update({h['uuid']:l for h,l in sc[:-1]+pc[:-1]})
 b.net={(attr(b.p,'Designator')[i],pin):v['padNet'] or '' for x,v in records(b.p,'PAD_NET').items() for _,i,pin,*rest in [json.loads(x)]}
 return b
def copper(d):return [v for v in records(d,'LAYER').values() if v['use'] and v['layerType'] in ('TOP','BOTTOM','SIGNAL','PLANE')]
def tracks(d):return [v for v in records(d,'LINE').values() if v['layerId'] in [l['layerId'] for l in copper(d)]]
def met(d):
 lines=tracks(d);vias=records(d,'VIA')
 out=dict(components=len(records(d,'COMPONENT')),pads=len(records(d,'PAD_NET')),routed_pads=sum(bool(v.get('padNet')) for v in records(d,'PAD_NET').values()),layers=len(copper(d)),lines=len(lines),vias=len(vias),pours=len(records(d,'POUR')),fills=len(records(d,'POURED')),tears=len(records(d,'TEARDROP')),nets=len({v['padNet'] for v in records(d,'PAD_NET').values() if v['padNet']}),length_mm=round(sum(hypot(v['endX']-v['startX'],v['endY']-v['startY']) for v in lines)*.0254,3))
 return out
def refpads(b):
 d=b.p;fs=attr(d,'Footprint');refs=attr(d,'Designator')
 for i,v in records(d,'PAD_NET').items():
  _,j,n,pid=json.loads(i);r=refs[j];c=d['COMPONENT',j]
  fp=fs.get(j)
  if not fp and r.startswith('SCREW'):fp=next(q for q,l in b.lib.items() if l.get(('META','META'),{}).get('title')=='M3螺丝' and ('PAD',pid) in l)
  p=b.lib[fp]['PAD',pid];bot=c['layerId']==2
  x,y=pos(c,p['centerX'],(-1 if bot else 1)*p['centerY']);angle=c['angle']+(-1 if bot else 1)*p['padAngle']
  yield (r,n,x,y,angle,p['defaultPad'],12 if p['layerId']==12 else c['layerId'],v['padNet'] or '')
def outline(x,y,a,s):
 u,v=s['width']/2,s['height']/2
 if s['padType']=='ELLIPSE':g=scale(Point(0,0).buffer(1,32),u,v)
 elif s['padType']=='OVAL':
  t=min(u,v)
  g=LineString([(-u+t,-v+t),(u-t,v-t)]).buffer(t,32) if abs(u-v)>.0001 else Point(0,0).buffer(t,32)
 elif s['padType']=='RECT':g=box(-u,-v,u,v)
 else:raise ValueError(s)
 return translate(rotate(g,a,origin=(0,0)),x,y)
def curve(p):
 pts=[(p[0],p[1])];i=2
 while i<len(p):
  if p[i]=='L':i+=1;continue
  if p[i]=='ARC':
   a=math.radians(p[i+1]);x,y=pts[-1];u,v=p[i+2:i+4];i+=4
   if abs(math.sin(a/2))>1.e-6:
    cx=(x+u-(v-y)/math.tan(a/2))/2;cy=(y+v+(u-x)/math.tan(a/2))/2
    m=max(2,int(abs(a)*12))
    for j in range(1,m):
     phi=a*j/m;pts.append((cx+(x-cx)*cos(phi)-(y-cy)*sin(phi),cy+(x-cx)*sin(phi)+(y-cy)*cos(phi)))
   pts.append((u,v))
  else:pts.append((p[i],p[i+1]));i+=2
 return [(x*10,y*10) for x,y in pts]
def geometry(b):
 d=b.p;pads=list(refpads(b));parts=collections.defaultdict(list);objs=[];same=[];nearest={};overlap=[]
 def obj(name,net,layer,g):objs.append((name,net,layer,g))
 for r,n,x,y,a,sh,l,net in pads:
  g=outline(x,y,a,sh);parts[r].append((n,x,y,l,net));obj(r+'.'+n,net,l,g)
 for i,p in records(d,'PAD').items():
  obj('NPTH.'+i,'',12,outline(p['centerX'],p['centerY'],p['padAngle'],p['defaultPad']))
 def compatible(l,m):return l==m or 12 in [l,m]
 for pa,pb in itertools.combinations(objs,2):
  a,n,l,g=pa;z,w,q,h=pb
  if not compatible(l,q):continue
  gap=round(g.distance(h)*.0254,5)
  if n==w and n:same.append([a,z,n,gap])
  if gap<=.00001:overlap.append([a,z,n,w,gap])
  if a.split('.')[0]==z.split('.')[0]:continue
  for u,v in [(a,z),(z,a)]:
   r=u.split('.')[0]
   if r not in nearest or nearest[r][0]>gap:nearest[r]=[gap,u,v]
 for i,v in records(d,'LINE').items():
  if v['layerId'] in (1,2):obj('track:'+i,v['netName'],v['layerId'],LineString([(v['startX'],v['startY']),(v['endX'],v['endY'])]).buffer(v['width']*.5))
 for i,v in records(d,'VIA').items():obj('via:'+i,v['netName'],12,Point(v['centerX'],v['centerY']).buffer(v['viaDiameter']/2))
 for i,v in records(d,'POURED').items():
  pour=d['POUR',json.loads(i)[1]]
  for j,part in enumerate(v['pourFill']):
   rings=[curve(p) for p in part['path']]
   if part['fill']:
    g=Polygon(rings[0]).buffer(0)
    for hole in rings[1:]:g=g.symmetric_difference(Polygon(hole).buffer(0))
   else:g=LineString(rings[0]).buffer(part['strokeWidth']*5)
   for k,h in enumerate(g.geoms if hasattr(g,'geoms') else [g]):obj(f'fill:{pour["layerId"]}.{j}.{k}',pour['netName'],pour['layerId'],h)
 tree=STRtree([o[-1] for o in objs]);graph=collections.defaultdict(set);allpins=collections.defaultdict(set)
 for i,(name,net,l,g) in enumerate(objs):
  if not net:continue
  if ':' not in name:allpins[net].add(name)
  for j in tree.query(g,predicate='intersects'):
   if i>=j:continue
   v,n,m,h=objs[j]
   if n==net and compatible(l,m):graph[name].add(v);graph[v].add(name)
 def path(a,goals):
  todo=collections.deque([[a]]);seen={a}
  while todo:
   row=todo.popleft();cur=row[-1]
   if cur in goals:return row
   for nxt in sorted(graph[cur]-seen):seen.add(nxt);todo.append(row+[nxt])
  return []
 opens={}
 for n,nn in allpins.items():
  unseen=set(nn);groups=[]
  while unseen:
   a=min(unseen);group={a};todo=[a]
   while todo:
    u=todo.pop()
    for v in graph[u]-group:group.add(v);todo.append(v)
   groups.append(sorted(group & nn));unseen-=group
  if len(groups)>1:opens[n]=groups
 pinrole={}
 for sid,r in attr(b.s,'Designator').items():
  if not r:continue
  sym=b.lib.get(attr(b.s,'Symbol').get(sid),{});names=attr(sym,'Pin Name')
  for j,n in attr(sym,'Pin Number').items():pinrole[r+'.'+str(n)]=names.get(j,'')
 rails={};flags=[]
 for r,pins in parts.items():
  if not re.fullmatch(r'U\d+|LDO\d+|USB\d+|J\d+|H\d+|P\d+',r):continue
  for n,x,y,l,net in pins:
   pin=r+'.'+n;role=pinrole.get(pin,'') or ''
   if not (re.match(r'^(VDD|VCC|V3$|VIN|VOUT|VSS|VREF|GND|AGND|VBAT|VI\+|VO-|V\+|V-|VEE|ADJ|TAB|AVDD|VDDA|AVCC|EP$)',role) or net in POWER|GROUND or role in ('IN','OUT') and r=='U2'):continue
   ret='AGND' if net in ('A3V3','VREF+') and 'AGND' in allpins else 'GND'
   ground=bool(re.match('^(VSS|GND|AGND|ADJ)',role))
   if ground and net not in GROUND:flags.append([pin,role,net])
   caps=[]
   if net and net not in GROUND:
    for ref,ps in parts.items():
     if not re.fullmatch('C[0-9]+',ref):continue
     for pn,cx,cy,cl,cn in ps:
      if cn!=net:continue
      for gn,gx,gy,gl,gnet in ps:
       if gnet!=ret:continue
       caps.append((hypot(x-cx,y-cy),ref,pn,gn,cl))
   land={r+'.'+a for a,_,_,_,s in pins if s==ret}
   row=dict(pin_name=role,net=net,pad_mil=[x,y],layer=l,return_net=ret,reference_ground_pins=sorted(land))
   if caps:
    distance,ref,pn,gn,cl=min(caps);sid=next(i for i,v in attr(b.s,'Designator').items() if v==ref)
    row.update(nearest_parallel_cap=ref,value=attr(b.s,'Value').get(sid),straight_mm=round(distance*.0254,3),cap_layer=cl,supply_objects=path(pin,{ref+'.'+pn}),return_objects=path(ref+'.'+gn,land))
   elif net in GROUND:row.update(to_pour=path(pin,{a for a,nn,_,_ in objs if nn==net and a.startswith('fill:')}))
   rails[pin]=row
 return dict(method='mil 源坐标。底面镜像本地 Y 后旋转。独立焊盘与过孔分开，矩形取包络，椭圆和腰圆多边形近似。按相交铜对象检查同网通路，POURED 曲线离散化，忽略泪滴及热阻。只检查连通和邻近，不推断旁路有效性、回路电感或工具净空。',nearest_other_pad_mm=nearest,same_net_pair_mm=same,pad_touch=overlap,disconnected_approx=opens,pin_net_conflict=flags,power_pins=rails,pad_count=len(pads),copper_objects=len(objs))
POWER={'VCC','5V','3V3','+5V','+3V3','+12V','VBUS','VBUS1','VBUS2','VBAT','EXT_BAT','A3V3'}
GROUND={'GND','AGND'}
