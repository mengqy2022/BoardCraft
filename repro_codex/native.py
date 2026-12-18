from pathlib import Path
import json,collections
loc=Path("E:/LCEDA-Pro/projects")
cases=dict(zip('ABCDE',[next(loc.glob(q)) for q in ['BoardCraft_LED_Rec_1797036661277','BoardCraft_B_STM32_R1','*四层对照重录','BoardCraft_D*重制','*G474*开发板']]))
def src(k,pcb=0): return max(cases[k].rglob('*.epcb2' if pcb else '*.esch2'),key=lambda p:p.stat().st_size)
def documents(p):
 d={}
 for line in p.read_text('utf-8-sig').split('\n'):
  if '||' not in line: continue
  a,b=line.split('||',1); b=b.removesuffix('|'); a=json.loads(a)
  if a['type']=='DOCHEAD':
   r=json.loads(b);f=d[r['uuid']]=[r,{}]
  else:
   ky=(a['type'],a.get('id',''))
   if b:
    try:f[1][ky]=json.loads(b)
    except:print(str(a)[:120],repr(line[-100:]));raise
   else:f[1].pop(ky,None)
 return list(d.values())
def get(k='A',pcb=0):
 return next(a for h,a in documents(src(k,pcb)) if h['docType'] in ('SCH_PAGE','PCB'))
def records(a,t):
 return {i:v for (j,i),v in a.items() if j==t}

from datetime import datetime
from math import sin,cos,radians,hypot
import hashlib,time,sys,subprocess,os,copy,base64
from functools import lru_cache
root=Path(__file__).resolve().parent.parent
def dump(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def write(p,x):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def key(s):return hashlib.sha256(('BCContest-Repro-'+s).encode()).hexdigest()[:16]
def attr(d,k):return {v['parentId']:v['value'] for v in records(d,'ATTR').values() if v['key']==k}
def rot(x,y,a):
 a=radians(a)
 return round(x*cos(a)-y*sin(a),4),round(x*sin(a)+y*cos(a),4)
def pos(c,x,y):
 dx,dy=rot(-x if c.get('isMirror') else x,y,c.get('angle',c.get('rotation',0)))
 return round(c['x']+dx,4),round(c['y']+dy,4)
def atom(t,i,v,num):return dump(dict(type=t,ticket=num,**({'id':i} if i else {})))+'||'+dump(v)+'|'
def data(doc):
 return '\n'.join([atom('DOCHEAD','',h,len(d)+2)+'\n'+'\n'.join(atom(t,i,v,m+1) for m,((t,i),v) in enumerate(d.items())) for h,d in doc])+'\n'
class Board:
 def __init__(self,k):
  self.k=k
  self.out=next((root/'examples').glob(k+'_*'))/'repro_codex'
  self.ev=self.out/'evidence'
  self.ev.mkdir(exist_ok=True,parents=True)
  self.name='BoardCraft_'+k+'_Codex'
  self.dir=self.out/self.name
  self.path=self.dir/(self.name+'.eprj3')
  self.page=self.dir/'sch'/'Main'/'P1.esch2'
  self.pcb=self.dir/'pcb'/'PCB1.epcb2'
  self.id={i:key(k+i) for i in ('board','sch','page','pcb','project')}
  self.libs=[]; self.raw=[]
  for j in range(2):
   docs=documents(src(k,j))
   self.libs.append([(h,d) for h,d in docs if h['docType'] in ('FOOTPRINT','DEVICE','SYMBOL','BLOB')])
   self.raw.append(next(d for h,d in docs if h['docType'] in ('SCH_PAGE','PCB')))
  self.lib={h['uuid']:d for lib in self.libs for h,d in lib}
  self.s,self.p=copy.deepcopy(self.raw)
  self.refs={r:i for i,r in attr(self.p,'Designator').items()}
  self.srefs={r:i for i,r in attr(self.s,'Designator').items() if r in self.refs}
  self.net={(attr(self.p,'Designator')[i],pin):v['padNet'] or '' for x,v in records(self.p,'PAD_NET').items() for _,i,pin,*rest in [json.loads(x)]}
  self.t=int(time.time()*1000)
 def header(self,typ,ident):
  return dict(docType=typ,uuid=self.id[ident],client=key('codex'),updateTime=self.t,version=str(self.t),user={})
 def pins(self,r):
  i=self.srefs[r];c=self.s['COMPONENT',i];d=self.lib[attr(self.s,'Symbol')[i]]
  ns=attr(d,'Pin Number'); names=attr(d,'Pin Name')
  return {str(ns[j]):(j,*pos(c,p['x'],p['y']),(p.get('rotation',0)+c.get('rotation',0))%360,names.get(j)) for j,p in records(d,'PIN').items() if j in ns}
 def pads(self):
  for i,d in records(self.p,'PAD_NET').items():
   _,j,num,pad=json.loads(i);r=attr(self.p,'Designator')[j]
   c=self.p['COMPONENT',j];fp=attr(self.p,'Footprint').get(j)
   if not fp:continue
   p=self.lib[fp].get(('PAD',pad))
   if not p:continue
   a=(p['padAngle']+c['angle'])%360
   yield r,num,*pos(c,p['centerX'],p['centerY']),a,p['defaultPad'],p['layerId'],self.net[r,num]
 def index(self):
  self.page.parent.mkdir(parents=True,exist_ok=True);self.pcb.parent.mkdir(parents=True,exist_ok=True)
  a=json.loads(next(cases[self.k].glob('*.eprj3')).read_text('utf-8-sig'))
  now=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
  b,s,g,p=[self.id[i] for i in ('board','sch','page','pcb')]
  common=dict(source='',version=str(self.t),updateTime=self.t)
  a.update(name=self.name,created_at=now,updated_at=now,content='BoardCraft 参赛版 · 独立复现 '+self.k,profile=dict(boards={b:dict(uuid=b,title='Board1',zIndex=1)},schematics={s:dict(uuid=s,name='Main',board=b,**common)},sheets={g:dict(uuid=g,title='P1',schematic_uuid=s,zIndex=1,**common)},pcbs={p:dict(uuid=p,title='PCB1',board=b,parent_uuid='',**common)},panels={},blockSymbols={},owner=a['profile']['owner'],simSchematics={},simulations={}))
  write(self.path,a)
  self.page.with_name('Main.ecfg').write_text(data([(self.header('SCH','sch'),{('META','META'):dict(title='Main',source='',board=b,zIndex=None)})]),encoding='utf8')
 def output(self,j,d=None):
  d=dict((self.s,self.p)[j] if d is None else d)
  d['META','META']=dict(title='PCB1',source='',board=self.id['board'],parent='',zIndex=None) if j else dict(title='P1',source='',schematic=self.id['sch'],zIndex=1)
  for (t,i),v in d.items():
   if t=='TEXT':v.setdefault('strikeout',False)
   if not j and t=='ATTR':
    for k in ('keyVisible','valueVisible','rotation','color','fillColor','fontFamily','fontSize','underline','italic','fontWeight','align'):v.setdefault(k,None)
   if t=='PRIMITIVE':v.setdefault('display',True)
   if t=='PREFERENCE':v.setdefault('preferenceConfig',{})
  f=(self.page,self.pcb)[j]
  f.write_text(data(self.libs[j]+[(self.header(*[('SCH_PAGE','page'),('PCB','pcb')][j]),d)]),encoding='utf8')
 def shift(self,r,x,y,pcb):
  d=(self.s,self.p)[pcb];i=(self.srefs,self.refs)[pcb][r];c=d['COMPONENT',i]
  for v in records(d,'ATTR').values():
   if v.get('parentId')==i and v.get('x')!=None and v.get('y')!=None:
    v['x']+=x-c['x'];v['y']+=y-c['y']
  c.update(x=x,y=y)
 def trace(self,n,w,pts,l=1):
  for (x,y),(u,v) in zip(pts,pts[1:]):
   if hypot(x-u,y-v)<.0001:continue
   self.p['LINE',key(str((n,x,y,u,v,l)))]=dict(partitionId='',groupId=0,netName=n,layerId=l,startX=x,startY=y,endX=u,endY=v,width=w,locked=False,zIndex=-1)
 def via(self,n,x,y):
  self.p['VIA',key(str((n,x,y)))]=dict(partitionId='',groupId=0,netName=n,ruleName='',centerX=x,centerY=y,holeDiameter=12,viaDiameter=24,viaType='NORMAL',topSolderExpansion=None,bottomSolderExpansion=None,locked=False,unusedInnerLayers=[],propagationDelay=0)
 def box(self,n,x,y,w,h):
  r,t=templates();rid=key('box'+n)
  self.s['RECT',rid]=dict(r,dotX1=x,dotY1=y,dotX2=x+w,dotY2=y-h,strokeColor='#7b9aa9',strokeWidth=1)
  self.s['TEXT',key('title'+n)]=dict(t,value=n,x=x+12,y=y-10,fontSize=13,color='#155876',fillColor=None)
 def wire(self,n,pts,idx):
  wid=key(str((n,idx,pts)));self.s['WIRE',wid]=dict(zIndex=100+idx)
  for m,((x,y),(u,v)) in enumerate(zip(pts,pts[1:])):
   self.s['LINE',key(wid+str(m))]=dict(fillColor=None,fillStyle=None,strokeColor=None,strokeStyle=None,strokeWidth=None,startX=x,startY=y,endX=u,endY=v,lineGroup=wid,yAxisDirection='up')
  x,y=pts[-1];self.s['ATTR',key(wid+'attr')]=dict(x=x,y=y,rotation=0,color=None,fontFamily=None,fontSize=8,fontWeight=None,italic=None,underline=None,align='RIGHT_BOTTOM' if x<pts[0][0] else 'LEFT_BOTTOM',value=n,keyVisible=False,valueVisible=True,key='NET',fillColor=None,parentId=wid,zIndex=None,yAxisDirection='up')
@lru_cache
def templates():
 d=get('E');return tuple(next(iter(records(d,t).values())) for t in ('RECT','TEXT'))
def cli(*args,limit=120,strict=True):
 p=subprocess.run(['lceda-pro',*map(str,args)],capture_output=True,timeout=limit)
 s=p.stdout.decode('utf8','replace')
 ls=[x for x in s.splitlines() if x.startswith('{"ok"')]
 if not ls:raise RuntimeError((s+p.stderr.decode('utf8','replace'))[-800:])
 x=json.loads(ls[-1])
 if strict and not x['ok']:raise RuntimeError(str(x)[:1000])
 return x['value'] if strict else x
class Session:
 def __init__(self,b):self.b=b
 def __enter__(self):
  self.sid=cli('open','--path',self.b.path,'--headless','true')['sessionId']
  time.sleep(3.0)
  print('session',self.sid,flush=True)
  return self
 def __exit__(self,*args):
  cli('session','close','--session',self.sid,'--destroy')
 def call(self,js):
  return cli('invoke','--session',self.sid,'--timeout','105000','--code',js)
 def activate(self,j):
  self.j=j
  u=self.b.id[('page','pcb')[j]]
  self.tab=self.call("let rows;for(let i=0;i<15;i++){rows=await eda."+("dmt_Pcb.getAllPcbsInfo()" if j else "dmt_Schematic.getAllSchematicPagesInfo()")+";if(rows?.length)break;await new Promise(r=>setTimeout(r,500))}if(rows?.length!==1)throw Error(JSON.stringify(rows));const u=rows[0].uuid,e=eda.dmt_EditorControl,t=await e.openDocument(u);await Promise.race([e.waitForDocumentReady(u),new Promise(resolve=>setTimeout(resolve,900))]);await e.activateDocument(t);return t")
  print("page",u,self.tab,flush=True)
  return self.tab
 def snap(self,f):
  v=self.call("const t='"+self.tab+"',e=eda.dmt_EditorControl;await e.zoomToAllPrimitives(t);await new Promise(r=>setTimeout(r,700));const b=await e.getCurrentRenderedAreaImage(t),a=new Uint8Array(await b.arrayBuffer());let s='';for(let i=0;i<a.length;i+=12000)s+=String.fromCharCode(...a.subarray(i,i+12000));return btoa(s)")
  f.write_bytes(base64.b64decode(v))
 def verify(self,j):
  self.activate(j)
  if not j:
   s=self.call("await eda.sch_Document.waitForAllDocsConsistent();return {drc:await eda.sch_Drc.check(true,false,true),wire:(await eda.sch_PrimitiveWire.getAll()).length,components:(await eda.sch_PrimitiveComponent.getAll()).length}")
   res=cli('invoke','--session',self.sid,'--code-file',root/'tools/check_sch_netname_uniqueness.js','--args',dump(dict(tabId=self.tab)),'--timeout','105000')
   write(self.b.ev/'names.json',res)
  else:
   s=self.call("await eda.pcb_PrimitivePour.rebuildAllCopperRegions();await new Promise(r=>setTimeout(r,1200));await eda.pcb_Document.save();const d=await eda.pcb_Drc.check(true,false,true);await eda.pcb_Document.startCalculatingRatline();await new Promise(r=>setTimeout(r,700));return {drc:d,rat:await eda.pcb_Document.getRatlines(),via:(await eda.pcb_PrimitiveVia.getAll()).length,lines:(await eda.pcb_PrimitiveLine.getAll()).length,components:(await eda.pcb_PrimitiveComponent.getAll()).length}")
  name=['schematic','pcb'][j]
  print(name,str(s)[:360],flush=True);write(self.b.ev/(name+'.json'),s)
  self.snap(self.b.ev/(name+'.png'))
def check(b):
 for j,p in enumerate((b.page,b.pcb)):
  v=cli('format','validate','--file',p,'--max-problems','8',strict=False)
  write(b.ev/('format'+str(j)+'.json'),v)
  print('format',j,v.get('value',{}).get('summary'),flush=True)
 with Session(b) as se:
  for j in [0,1]:se.verify(j)
