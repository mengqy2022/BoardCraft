from native import *
from design import label
def place(b):
 e=b.k=='E'
 def at(r,x,y,a=0):
  c=b.p['COMPONENT',b.refs[r]]
  if c.get('locked'):
   assert hypot(x-c['x'],y-c['y'])<.8 and (c['angle']-a)%360==0,(r,c['x'],c['y'],x,y)
   return
  b.shift(r,x,y,1);c['angle']=a
 def sil(t,x,y,size=48):
  b.p['STRING',key(t+str(x))]=dict(partitionId='',groupId=0,layerId=3,x=x,y=y,text=t,fontFamily='Times New Roman' if e else 'Arial',fontSize=size,strokeWidth=6,bold=0,italic=0,origin='CENTER_MIDDLE',angle=0,reverse=False,expansion=0,mirror=False,locked=False,zIndex=-1,specialColor=None)
 for v in records(b.p,'ATTR').values():
  if v['key'] in ('Name','Designator'):v.update(valueVisible=False,fontFamily='Times New Roman' if e else 'Arial',fontSize=48 if e else 37,strokeWidth=6,angle=0)
 for i,v in records(b.p,'RULE').items():
  if '"TRACK","copperThickness1oz"' in i:v['ruleContext']['track']['content'][0].update(stroMin=10,stroDef=10)
  if e and '"SAFE","copperThickness1oz"' in i:
   for item in v['ruleContext']['safeSpacing']:
    for line in item['content']:
     for j,a in enumerate(line):
      if 0<a<6:line[j]=6
 if e:
  for v in records(b.p,'POLY').values():
   if v['layerId']==11:v.update(width=10,locked=True,path=['R',0,2755.9055,1771.6535,2755.9055,0,118.1102])
  for v in records(b.p,'POUR').values():v['path']=[['R',12,2743.9055,1747.6535,2731.9055,0,106.11]]
  for r in 'USB1 USB2 P1 SW1 SW2 SW3 H1 U5 U7'.split():b.p['COMPONENT',b.refs[r]]['locked']=True
  b.p['COMPONENT',b.refs['U5']]['angle']=180
  for r,x,y,a in [('U6',575,635,0),('U4',1450,1230,90),('U1',1330,450,90),('U2',834,422,90),('U3',1475,776,-90),('X2',1130,1790,180),('X1',916,1800,90),('BUZZER1',545,1995,-90),('Q1',365,1860,0),('D2',372,2020,90),('D1',1220,1645,180),('LED1',960,2290,180),('LED2',960,2150,180)]:at(r,x,y,a)
  for j,(x,y,a) in enumerate([(1585,526,0),(1550,995,0),(1270,1000,0),(512,1305,180),(680,1700,0),(515,1213,180),(1088,1040,0),(1220,1510,0),(1110,1665,0),(686,442,0),(436,427,180),(860,1680,180),(706,2090,0),(1190,2255,90),(1190,2100,90),(1270,1860,90),(980,1930,90),(858,1930,90),(1182,1920,90),(1040,1875,90)],1):at('C'+str(j),x,y,a)
  for j,(x,y,a) in enumerate([(1435,321,0),(950,325,90),(842,300,0),(343,310,180),(1515,1435,0),(810,2290,0),(815,2150,0),(790,1825,0),(1345,1500,180),(435,1635,0),(372,1320,-90),(372,1430,-90),(520,1775,0),(365,1715,0),(344,2170,90)],1):at('R'+str(j),x,y,a)
  for t,x,y in [('USB',1165,80),('UART',592,80),('BOOT',1280,2558),('RST',884,2558),('KEY',490,2558),('TFT',1420,2460),('PWR',1080,2280),('IO',1075,2120),('EXT',183,2490),('GND',494,2385),('3V3',644,2385),('SCL',790,2385),('SDA',933,2385),('RES DC CS BL',1200,2385)]:sil(t,x,y)
 else:
  for v in records(b.p,'POUR').values():v['path']=[['R',120,-120,2160,1360,0,0]]
  for r,x,y,a in [('U1',1130,-740,0),('U2',548,-418,180),('U3',1790,-650,0),('J1',235,-210,0),('J2',1070,-188,0),('SW1',350,-1220,0),('Y1',1060,-1175,0),('R1',762,-810,0),('R2',918,-400,0),('R3',1490,-1170,0)]:at(r,x,y,a)
  for j,(x,y,a) in enumerate([(880,-870,180),(1405,-630,0),(1030,-470,180),(1210,-1008,0),(890,-1340,180),(1230,-1340,0),(1510,-1040,0),(323,-520,180),(780,-417,0)],1):at('C'+str(j),x,y,a)
  for t,x,y in [('5V   GND',226,-320),('DIO  CLK',1070,-288),('RESET',343,-1380),('8 MHz',1060,-1405),('UART  /  CH340C',1810,-354),('STM32F103C8T6',1800,-1280)]:sil(t,x,y,38)
 for v in records(b.p,'POUR').values():v['name']='GND_'+str(v['layerId'])
 outline=[v['path'] for v in records(b.p,'POLY').values() if v['layerId']==11]
 write(b.ev/'layout.json',dict(outline=outline,components={r:[c['x'],c['y'],c['angle'],c['layerId'],c['locked']] for r,i in b.refs.items() for c in [b.p['COMPONENT',i]]},pads=list(b.pads())))
if __name__=='__main__':
 from design import build
 for k in sys.argv[1]:
  b=build(k)
  print(k,len(records(b.s,'WIRE')),len(list(b.pads())))
