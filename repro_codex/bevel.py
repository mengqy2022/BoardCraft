from checks import *
from finish import add_tears
from audit import stage
from recheck import inspect
from movie import record
import zipfile
def bevel(k):
 b=live(fixed() if k=='F' else Board(k))
 snap=b.ev/'pre_bevel.zip'
 if not snap.exists():
  with zipfile.ZipFile(snap,'w',8) as z:
   for f in [*b.dir.rglob('*'),*b.ev.glob('*.json'),*b.ev.glob('*.png')]:
    if f.is_file():z.write(f,f.relative_to(b.out))
 def rollback():
  with zipfile.ZipFile(snap) as z:
   for n in z.namelist():(b.out/n).write_bytes(z.read(n))
  live(b)
 rollback()
 d=b.p;vias=list(records(d,'VIA').values());ps=list(refpads(b));turns=corners(d)
 b.libs[1]=documents(b.pcb)[:-1]
 for t,i in list(d):
  if t in ('POURED','TEARDROP'):del d[t,i]
 for n,l,x,y in turns:
  if any(z['netName']==n and hypot(x-z['centerX'],y-z['centerY'])<z['viaDiameter']/2 for z in vias) or any(p[7]==n and outline(*p[2:6]).contains(Point(x,y))for p in ps):continue
  rows=[(i,r)for i,r in records(d,'LINE').items() if r['netName']==n and r['layerId']==l and (x,y) in ((r['startX'],r['startY']),(r['endX'],r['endY']))]
  assert len(rows)==2
  step=min(8 if k in 'DF' else 5,*(max(abs(v['startX']-v['endX']),abs(v['startY']-v['endY']))*.8 for i,v in rows))
  pts=[]
  for i,r in rows:
   side='start' if (x,y)==(r['startX'],r['startY']) else 'end'
   end='end' if side=='start' else 'start'
   dx=r[end+'X']-x;dy=r[end+'Y']-y;factor=step/max(abs(dx),abs(dy))
   r[side+'X']=round(x+dx*factor,5);r[side+'Y']=round(y+dy*factor,5)
   pts.append((r[side+'X'],r[side+'Y']))
  b.trace(n,rows[0][1]['width'],pts,l)
 b.output(1)
 for phase in (0,1):
  if phase:add_tears(b)
  stage(b,False,False)
  res=load(b.ev/'pcb.json')
  if res['drc'] or res['rat']['total'] or load(b.ev/'diff.json')['pins']:
   write(b.ev/'corner-trial.json',res);rollback();print(k,'rolled back',flush=True);return
 print(k,'bevel done',flush=True)
if __name__=='__main__':
 for k in sys.argv[1]:bevel(k)
