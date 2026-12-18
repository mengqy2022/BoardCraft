from finalize_replay import *
from shapely import unary_union
def propose(b):
 d=b.p;ls=records(d,'LINE')
 shapes=[];names=[];layers=[];part=[]
 def add(net,l,g,t):
  names.append(net);layers.append(l);shapes.append(g);part.append(t)
 for r,n,x,y,a,sh,l,net in refpads(b):add(net,l,outline(x,y,a,sh),r+'.'+n)
 for i,v in records(d,'PAD').items():add('',12,outline(v['centerX'],v['centerY'],v['padAngle'],v['defaultPad']),i)
 for i,v in records(d,'VIA').items():add(v['netName'],12,Point(v['centerX'],v['centerY']).buffer(v['viaDiameter']/2),'via')
 terms=len(names)
 chains=collections.defaultdict(list);seg={}
 for i,v in ls.items():
  if v['layerId'] not in (1,2):continue
  n=v['netName'];l=v['layerId'];a=(v['startX'],v['startY']);z=(v['endX'],v['endY'])
  g=LineString([a,z]);add(n,l,g.buffer(v['width']*.5),i)
  if n not in POWER|GROUND:continue
  seg[i]=g
  for x,y in (a,z):chains[n,l,x,y].append(i)
 tree=STRtree(shapes);adj=collections.defaultdict(set)
 for (n,l,x,y),ids in chains.items():
  if len(ids)!=2:continue
  p=Point(x,y)
  if any(names[j]==n and layers[j] in (l,12) and (j<terms or part[j] not in ids and seg[part[j]].distance(p)<.1)for j in tree.query(p,predicate='intersects')):continue
  adj[ids[0]].add(ids[1]);adj[ids[1]].add(ids[0])
 seen=set();rows=[]
 for i in seg:
  if i in seen:continue
  ids={i};todo=[i]
  while todo:
   cur=todo.pop()
   for v in adj[cur]-ids:ids.add(v);todo.append(v)
  seen.update(ids);n=ls[i]['netName'];l=ls[i]['layerId'];length=sum(seg[j].length for j in ids)
  g=unary_union([seg[j]for j in ids])
  others=[(g.distance(shapes[j]),int(j))for j in tree.query(g.buffer(50)) if names[j]!=n and layers[j] in (l,12)]
  dist,j=min(others) if others else (50,None)
  new=20 if dist>=16.45 else 10
  rows.append(dict(net=n,layer=l,tracks=sorted(ids),widths=sorted({ls[j]['width']for j in ids}),min_clearance_at_20mil=round(dist-10,3),nearest=part[j] if j!=None else None,obstacle_net=names[j] if j!=None else None,mm=round(length*.0254,3),proposed=new))
 return rows
def apply(k):
 b=live(Board(k));d=b.p
 rows=propose(b);snap=b.ev/'pre_wide.zip'
 if snap.exists():raise ValueError(snap)
 with zipfile.ZipFile(snap,'w',8) as z:
  for f in [*b.dir.rglob('*'),*b.ev.glob('*.json'),*b.ev.glob('*.png')]:
   if f.is_file():z.write(f,f.relative_to(b.out))
 def rollback():
  with zipfile.ZipFile(snap) as z:
   for n in z.namelist():(b.out/n).write_bytes(z.read(n))
  live(b)
 for trial in range(2):
  rollback();d=b.p;b.libs[1]=documents(b.pcb)[:-1]
  for t,i in list(d):
   if t in ('POURED','TEARDROP'):del d[t,i]
  changed=0
  for row in rows:
   if row['proposed']!=20 or trial and row['net'] in GROUND:continue
   for i in row['tracks']:
    if d['LINE',i]['width']==10:changed+=1;d['LINE',i]['width']=20
  print(k,'widened',changed,flush=True)
  b.output(1);ok=True
  for phase in (0,1):
   if phase:add_tears(b)
   stage(b,False,False);o=load(b.ev/'pcb.json')
   if o['drc'] or o['rat']['total'] or load(b.ev/'diff.json')['pins']:
    write(b.ev/('width-trial-'+str(trial)+'.json'),o);ok=False;break
  if ok:break
 if not ok:
  rollback();print('rolled back',k);return
 for r in rows:r.update(final_mil=sorted({d['LINE',i]['width'] for i in r['tracks']}))
 write(b.ev/'width.json',dict(units='mil',note='相邻节点间仅整段加宽。20 mil 试算剩余间隙至少 6.45 mil。未满足则保留 10 mil。距离截断于 50 mil。回地变化以重铺后的原生 DRC 及飞线为准。',trial=trial,changed=changed,segments=rows))
 refresh(b);inspect(b)
if __name__=='__main__':
 for k in sys.argv[1]:apply(k)
