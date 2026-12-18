from native import *
from finish import add_tears
from audit import stage
from d_fix import fixed
import zipfile
def adjust(k):
 b=fixed() if k=='F' else Board(k)
 snap=b.ev/'pre_rework.zip'
 if not snap.exists():
  with zipfile.ZipFile(snap,'w',8) as z:
   for f in [*b.dir.rglob('*'),*b.ev.glob('*.json')]:
    if f.is_file():z.write(f,f.relative_to(b.out))
 with zipfile.ZipFile(snap) as z:
  for f in [b.path,b.page,b.pcb]:f.write_bytes(z.read(f.relative_to(b.out).as_posix()))
 q=json.loads(b.path.read_text('utf-8-sig'))
 q['default_sheet']=q['config']['defaultSheet']=b.id['page']
 if k=='D':q['content']='严禁投板上电 · 对照用 · U6.7 VSS/VSSA 原图误接 +3V3'
 write(b.path,q)
 s=documents(b.page);s[-1][1]={('CANVAS','CANVAS'):dict(originX=0,originY=0),**s[-1][1]}
 b.page.write_bytes(data(s).encode('utf-8'))
 if k in 'ABE':return
 p=documents(b.pcb);b.libs[1]=p[:-1];b.p=d=p[-1][1]
 for (t,i),v in list(d.items()):
  if t in ('POURED','TEARDROP'):del d[t,i]
  if t=='ATTR' and v.get('key')=='Designator' or t=='STRING':
   v.update(fontFamily='Arial')
   if k=='C' and t=='ATTR':v.update(fontSize=38)
  if t=='RULE' and '"TRACK","copperThickness1oz"' in i:v['ruleContext']['track']['content'][0].update(stroMin=10,stroDef=10)
 if k=='C':
  b.shift('U2',878,480.3,1)
  for i,v in records(d,'LINE').items():
   if v['layerId']!=2:continue
   n=v['netName'];x,y,u,w=[v[a] for a in ('startX','startY','endX','endY')]
   if n.startswith(('USB_D','PA10/USART','PA9/USART')) or (n=='GND' and x==772.39) or (n=='3V3' and x==983.61 and (y in (539.4,389.4) or w==539.4)):del d['LINE',i]
  for n,pts in [('USB_D+',[(313,417),(354,417),(358,421),(696,421),(711.7,405.3),(772.39,405.3)]),('USB_D-',[(313,447),(354,447),(358,443),(696,443),(708.3,455.3),(772.39,455.3)]),('PA9/USART0_TX',[(1046,413),(1046,440),(1030.7,455.3),(983.61,455.3)]),('PA10/USART0_RX',[(1075,413),(1075,480),(1049.7,505.3),(983.61,505.3)]),('3V3',[(919.4,389.4),(935.3,405.3),(983.61,405.3),(1000,405.3),(1015.9,389.4),(1100.4355,389.4)])]:b.trace(n,10,pts,2)
  b.trace('3V3',20,[(983.61,609.3),(983.61,555.3),(1025,555.3),(1040.9,539.4),(1070.8505,539.4)],2)
  b.trace('GND',15,[(772.39,505.3),(806.1,505.3),(822,489.4)],2)
  b.via('GND',377.5,468)
  next(reversed(records(d,'VIA').values()))['viaDiameter']=22
 else:
  # Recover the two USB mouths and redraw their breakout, keeping the connector coordinates and pin names.
  for i,v in records(d,'LINE').items():
   if v['netName'].startswith('USB_D'):del d['LINE',i]
  b.trace('USB_D-',10,[(565.3441,1562.4615),(540,1562.4615),(527,1575.4615),(527,1588.8315),(540,1601.8315),(565.3441,1601.8315),(613,1601.8315),(724.6685,1713.5),(793.6,1713.5),(807.4,1699.7),(807.4,1676),(796.4,1665),(784.39,1665),(759.39,1640)])
  b.trace('USB_D+',10,[(565.3441,1542.7815),(590,1542.7815),(601,1553.7815),(601,1571.1515),(590,1582.1515),(565.3441,1582.1515)])
  b.trace('USB_D+',10,[(590,1582.1515),(644,1582.1515),(751.8485,1690),(759.39,1690)])
  for i,v in records(d,'LINE').items():
   if v['netName']=='VBUS' and 563<=v['startX']<=646 and 1468<=v['startY']<=1678 and 560<v['endX']<651 and 1470<=v['endY']<=1678:del d['LINE',i]
  b.trace('VBUS',20,[(565.3441,1666.9164),(588.41,1666.9164),(597.9819,1666.9164),(626.9776,1666.9164),(643.0836,1666.9164),(645,1665)])
  b.trace('VBUS',20,[(565.3441,1477.3112),(587.3185,1477.3112),(595,1477.3112),(600.1385,1477.3112),(628.075,1477.3112)])
  b.trace('VBUS',20,[(595,1477.3112),(595,1480),(620,1505),(630,1505),(635,1510)])
  for m,(t,x,y) in enumerate([('USB',610,1835),('SWD',1280,1905),('UART',2050,1905),('RST',1015,547),('K1',1710,547),('K2',2400,547),('K3',3100,547),('0-20 mA',3140,1870)]):
   b.p['STRING',key('dmsg'+str(m))]=dict(partitionId='',groupId=0,layerId=3,x=x,y=y,text=t,fontFamily='Arial',fontSize=38,strokeWidth=6,bold=0,italic=0,origin='CENTER_MIDDLE',angle=0,reverse=False,expansion=0,mirror=False,locked=False,zIndex=-1,specialColor=None)
 if k=='F':
  # Separate candidate, never move the pin-for-pin comparison board.
  assert not d['COMPONENT',b.refs['C17']]['locked']
  b.shift('C17',1997.44,884.44,1);d['COMPONENT',b.refs['C17']]['angle']=270
  for v in records(d,'ATTR').values():
   if v['parentId']==b.refs['C17'] and v.get('key')=='Designator':v.update(x=1810,y=923,fontSize=34,angle=0,origin='CENTER_MIDDLE')
  for i,v in records(d,'LINE').items():
   if v['layerId']==1 and v['netName']=='+3V3' and v['startX'] in (1737.56,1752.8773,1921.8,1932.1173,1984.0198,1999.0528) and v['startY']>=1000:del d['LINE',i]
  b.trace('+3V3',20,[(1737.56,1025),(1802,1025),(1915,912),(1997.44,912)])
  b.trace('+3V3',10,[(1997.44,912),(1997.44,971.93)])
  b.trace('GND',20,[(1997.44,856.88),(1997.44,865)])
 b.output(1)
 for f in (b.page,b.pcb):print(cli('format','validate','--file',f)['summary'])
 stage(b,False,True)
 o=json.loads((b.ev/'pcb.json').read_text('utf8'))
 if o['drc'] or o['rat']['total']:return
 add_tears(b);stage(b,False,True)
if __name__=='__main__':
 for k in sys.argv[1]:adjust(k)
