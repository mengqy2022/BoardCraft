from native import *
from audit import stage
from math import *
def add_tears(b):
 h,d=documents(b.pcb)[-1]
 b.p=d
 b.libs[1]=[(h,g) for h,g in documents(b.pcb) if h['docType']!='PCB']
 b.t=int(time.time()*1000)
 assert h['uuid']==b.id['pcb']
 o=json.loads((b.ev/'pcb.json').read_text('utf8'))
 assert o['drc']==[] and o['rat']['total']==0
 if len(records(d,'TEARDROP')):return
 write(b.ev/'first_pass.json',dict(utc=datetime.now().astimezone().isoformat(),sha256=sha(b.pcb),result=o))
 holes=[(i,v['netName'],v['centerX'],v['centerY'],v['viaDiameter']/2,0) for i,v in records(d,'VIA').items()]
 for i,v in records(d,'PAD_NET').items():
  _,cid,n,pid=json.loads(i)
  c=d['COMPONENT',cid];fp=attr(d,'Footprint').get(cid)
  if not fp:continue
  p=b.lib[fp].get(('PAD',pid))
  if not p or c['layerId']!=1:continue
  w=p['defaultPad'];r=min(w['width'],w['height'])/2
  if r<12 or r>42:continue
  holes.append((cid+pid,v['padNet'],*pos(c,p['centerX'],p['centerY']),r,1 if p['layerId']==1 else 0))
 for i,v in records(d,'LINE').items():
  if v['layerId'] not in (1,2):continue
  for end in ('start','end'):
   other='end' if end=='start' else 'start'
   x,y=v[end+'X'],v[end+'Y'];dx,dy=v[other+'X']-x,v[other+'Y']-y
   length=hypot(dx,dy);w=v['width']/2
   for ref,n,px,py,r,l in holes:
    if n!=v['netName'] or not n or l and l!=v['layerId'] or hypot(x-px,y-py)>1.35 or length<r+10 or w>r*.6:continue
    a,b0=dx/length,dy/length
    def proj(u,z):return [round(x+u*a-z*b0,4),round(y+u*b0+z*a,4)]
    w1=min(w+2.6,r*.67);wide=.63*r;tip=r+7
    path=[*proj(tip,w),'L',*proj(wide,w1),*proj(wide,-w1),*proj(tip,-w),*proj(tip,w)]
    d['TEARDROP',key(i+ref)]=dict(partitionId='',netName=n,layerId=v['layerId'],path=path,groupId=0,refs=[i,ref],locked=False)
    break
 print(b.k,'teardrops',len(records(d,'TEARDROP')),flush=True)
 b.output(1)
def finalize(k):
 b=Board(k)
 add_tears(b)
 for i,f in enumerate((b.page,b.pcb)):
  v=cli('format','validate','--file',f,'--max-problems','12',strict=False)
  write(b.ev/('format'+str(i)+'.json'),v)
  print(k,'format',i,v['value']['summary'],flush=True)
 stage(b,False,True)
if __name__=='__main__':
 for k in sys.argv[1]:
  try:finalize(k)
  except Exception:
   import traceback;traceback.print_exc()
