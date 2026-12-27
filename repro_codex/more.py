from design import clear_s,clear_p,label
from native import *
sys.path.insert(0,str(root/'tools'))
from d_readonly_source import require
def assign(b):
 for ky in list(b.p):
  if ky[0]=='NET':del b.p[ky]
 template=next(iter(records(b.raw[1],'NET').values()))
 for n in sorted(set(b.net.values())):b.p['NET',dump(['NET',n])]=dict(template,differentialName=None,isPositiveNet=False)
 for i,v in records(b.p,'PAD_NET').items():
  _,j,n,*_=json.loads(i)
  v['padNet']=b.net[attr(b.p,'Designator')[j],n]
def refdraw(b):
 c=b.k=='C';s=b.s
 if c:
  s=documents(root/'../../projects/Skill_Demo_GD32E230_R1/review/P1_ORIGINAL.esch')[0][1]
  b.p=documents(root/'../../projects/Skill_Demo_GD32E230_R1/review/ORIGINAL.epcb')[0][1]
 else:
  ev=b.out.parent/'evidence'
  nls=json.loads(json.loads(require('raw_schematic.json').read_text('utf-8-sig'))['value']['nl'])['components']
  inp={(v['props']['Designator'],pn):p['net'] for v in nls.values() for pn,p in v['pinInfoMap'].items()}
  assert set(inp)==set(b.net)
  remap={n:inp[r,p] for (r,p),n in b.net.items()}
  assert len(remap)==len(set(remap.values())) and all(remap[n]==inp[pin] for pin,n in b.net.items())
  b.net=inp;write(b.ev/'source_names.json',remap)
  for t in ['LINE','VIA']:
   for v in records(b.p,t).values():v['netName']=remap[v['netName']]
  for v in records(s,'ATTR').values():
   if v.get('key')=='NET':v['value']=remap.get(v['value'],v['value'])
 b.s={};wires=records(s,'WIRE')
 named=attr(s,'NET')
 endpoints=collections.defaultdict(list)
 for (t,i),v in s.items():
  if t in ('LINE','WIRE') or t=='ATTR' and v.get('parentId') in wires:continue
  if t=='TEXT':
   v.update(color='#125378',fontWeight=True,fillColor=None,value=v['value'].replace('&amp;',' / '),fontSize=14 if c else 10)
  if t=='RECT':v.update(strokeColor='#7095ac',strokeWidth=1,fillColor=None)
  b.s[t,i]=v
 pins=collections.defaultdict(set)
 for r in b.srefs:
  for n,(pid,x,y,a,fn) in b.pins(r).items():
   if b.net.get((r,n)):pins[x,y].add(b.net[r,n])
 for i,v in records(s,'LINE').items():
  endpoints[v['lineGroup']].append(((v['startX'],v['startY']),(v['endX'],v['endY'])))
 used=set();problems=[]
 for j,(i,wire) in enumerate(wires.items()):
  segs=endpoints[i]
  if not segs:continue
  nets={n for pair in segs for xy in pair for n in pins[xy]}
  name=named.get(i) or (next(iter(nets)) if len(nets)==1 else None)
  if c and not named.get(i):
   tips={xy for pair in segs for xy in pair}
   name={(640,-710):'$1N1688',(690,-710):'$1N1691',(1080,-725):'$1N1825',(1080,-705):'$1N1829'}.get(segs[0][0],name)
   if (1080,-705) in tips:name='$1N1829'
  if not c:
   axy=segs[0][0]
   if axy in ((915,745),(915,765),(930,480)):name={(915,745):'$1N60',(915,765):'$1N59',(930,480):'GND'}[axy]
  if not name:problems.append((i,name,sorted(nets)))
  wid=key(b.k+'w'+str(j))
  b.s['WIRE',wid]=dict(wire)
  for ji,((x,y),(u,v)) in enumerate(segs):
   b.s['LINE',key(wid+str(ji))]=dict(lineGroup=wid,startX=x,startY=y,endX=u,endY=v,strokeColor=None,strokeWidth=None,strokeStyle=None,fillColor=None,fillStyle=None,**({} if c else {'yAxisDirection':'up'}))
  a=next((v for v in records(s,'ATTR').values() if v['parentId']==i and v['key']=='NET'),None)
  if not c and segs[0][0] in [(420,740),(1020,685)]:
   name={(420,740):'$1N21',(1020,685):'$1N69'}[segs[0][0]]
   if a:a.update(value=name,valueVisible=False)
  if a:b.s['ATTR',key(wid+'n')]=dict(a,parentId=wid)
  elif name:
   x,y=segs[0][0];b.s['ATTR',key(wid+'n')]=dict(parentId=wid,key='NET',value=name,keyVisible=False,valueVisible=False,x=x,y=y,rotation=0,align=None,fontFamily=None,color=None,fontSize=None,fillColor=None,fontWeight=None,italic=None,underline=None,strikeout=None,zIndex=None,**({} if c else {'yAxisDirection':'up'}))
 write(b.ev/'wire_review.json',problems)
 print('wire_review',len(problems),str(problems)[:120],flush=True)
 a=b.p
 lines=list(records(a,'LINE').values());vias=list(records(a,'VIA').values())
 clear_p(b);assign(b)
 for v in lines:
  if v['layerId'] in (1,2):b.trace(v['netName'],v['width'],[(v['startX'],v['startY']),(v['endX'],v['endY'])],v['layerId'])
 for v in vias:
  if c and v['netName']=='+5V' and v['centerY']==328:v.update(centerY=334,viaDiameter=24)
  if c and v['netName']=='+5V' and v['centerY']==306:v.update(viaDiameter=24)
  b.p['VIA',key(dump(v))]=dict(v)
 if c:
  for v in records(b.p,'LINE').values():
   if v['netName']=='+5V':
    for side in ['start','end']:
     if v[side+'X']==350 and v[side+'Y']==328:v[side+'Y']=334
 for i,v in records(b.p,'POUR').items():v.update(name='GND_'+str(v['layerId']))
def make(b):
 if b.k in 'CD':refdraw(b)
 else:
  from circuit import create
  create(b)
