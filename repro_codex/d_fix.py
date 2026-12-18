from native import *
from audit import stage
from finish import add_tears
def fixed():
 b=Board('D'); b.out=b.out/'U6_GND';b.ev=b.out/'evidence';b.ev.mkdir(parents=True,exist_ok=True)
 b.name='BoardCraft_D_U6_GND'; b.dir=b.out/b.name; b.path=b.dir/(b.name+'.eprj3')
 b.pcb=b.dir/'pcb'/'PCB1.epcb2';b.page=b.dir/'sch'/'Main'/'P1.esch2'
 b.id={i:key('DrevB'+i) for i in b.id}
 return b
def build():
 ref=Board('D');b=fixed()
 a=documents(ref.page);c=documents(ref.pcb);b.libs=[a[:-1],c[:-1]];b.s=a[-1][1];b.p=c[-1][1]
 b.index()
 q=json.loads(b.path.read_text('utf8'));q['default_sheet']=q['config']['defaultSheet']=b.id['page'];q['content']='独立勘误候选 · 仅供学习 · U6.7 VSS/VSSA 接地';write(b.path,q)
 s=b.s;w=next(v['lineGroup'] for v in records(s,'LINE').values() if (v['startX'],v['startY'])==(80,410));assert attr(s,'NET')[w]=='+3V3'
 for v in records(s,'LINE').values():
  if v['lineGroup']==w:v.update(endX=50)
 for v in records(s,'ATTR').values():
  if v.get('parentId')==w and v['key']=='NET':v.update(value='GND',x=50,y=410,align='RIGHT_BOTTOM')
 b.s={('CANVAS','CANVAS'):dict(originX=0,originY=0),**b.s}
 for i,v in records(b.p,'PAD_NET').items():
  _,j,n,_=json.loads(i)
  if attr(b.p,'Designator')[j]=='U6' and n=='7':v['padNet']='GND'
 for (t,i),v in list(b.p.items()):
  if t in ('POURED','TEARDROP'):del b.p[t,i]
  if t=='LINE' and v['netName']=='+3V3' and v['endX']==2056.49 and v['endY']==971.93:del b.p[t,i]
  if t=='ATTR' and v.get('key')=='Designator':v.update(fontFamily='Arial')
 b.trace('GND',10,[(2056.4935,971.932),(2056.4935,911.4935),(2050,905),(2050,895)])
 b.output(0);b.output(1)
 for f in (b.page,b.pcb):print(cli('format','validate','--file',f)['summary'])
 stage(b,False,True)
 o=json.loads((b.ev/'pcb.json').read_text('utf8'))
 if o['drc'] or o['rat']['total']:return
 assert o['pins']['U6']['pins']['7']=='GND'
 add_tears(b);stage(b,False,True)
if __name__=='__main__':build()
