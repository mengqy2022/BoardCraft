from native import *
def clear_p(b):
 for t,i in list(b.p):
  if t in ('POURED','TEARDROP','VIA') or t=='LINE' and b.p[t,i]['layerId'] in (1,2,15,16):del b.p[t,i]
def clear_s(b):
 w=records(b.s,'WIRE')
 for (t,i),v in list(b.s.items()):
  if t in ('LINE','WIRE','RECT','TEXT') or t=='ATTR' and (v.get('parentId') in w or v['key']=='NO_CONNECT'):del b.s[t,i]
def label(b,r,x,y):
 for v in records(b.p,'ATTR').values():
  if v['key']=='Designator' and v['parentId']==b.refs[r]:
   v.update(x=x,y=y,angle=0,fontFamily='Arial',fontSize=37,strokeWidth=6,origin='CENTER_MIDDLE',valueVisible=True)
def led(b):
 clear_p(b);clear_s(b)
 for r,x,y in [('J1',160,480),('C1',320,480),('C2',470,480),('R1',650,480),('LED1',790,480),('SW1',960,470)]:b.shift(r,x,y,0)
 for args in [('01   5 V 输入与滤波',55,630,490,290),('02   限流与指示',560,630,300,290),('03   按下点亮',875,630,225,290)]:b.box(*args)
 for j,(n,pts) in enumerate([
 ('VCC',[(140,485),(110,485),(110,560),(300,560),(300,480)]),('VCC',[(300,560),(450,560),(450,480)]),('VCC',[(450,560),(590,560),(590,480),(630,480)]),
 ('GND',[(140,475),(110,475),(110,390),(340,390),(340,480)]),('GND',[(340,390),(490,390),(490,480)]),('GND',[(490,390),(940,390),(940,450)]),
 ('GND',[(940,390),(980,390),(980,450)]),('LED',[(670,480),(770,480)]),('KEY',[(810,480),(940,480)]),('KEY',[(940,480),(940,535),(980,535),(980,480)])]):
  b.wire(n,pts,j)
 groups={}
 for i,v in list(records(b.s,'ATTR').items()):
  if v['key']!='NET':continue
  n=v['value'];wid=v['parentId']
  if n not in groups:
   groups[n]=wid;v.update(x={'VCC':165,'GND':165,'LED':700,'KEY':885}[n],y={'VCC':560,'GND':390,'LED':480,'KEY':480}[n],align='LEFT_BOTTOM',fontSize=10)
  else:
   del b.s['ATTR',i];del b.s['WIRE',wid]
   for l in records(b.s,'LINE').values():
    if l['lineGroup']==wid:l['lineGroup']=groups[n]
 for r,x,y,ty in [('J1',95,-246,-115),('C1',265,-256.63,-140),('C2',403,-268.44,-140),('R1',570,-256.63,-140),('LED1',737,-187.57,-90),('SW1',1020,-230.9,-70)]:
  b.shift(r,x,y,1);label(b,r,x,ty)
 b.trace('VCC',20,[(95,-296),(265,-296),(403,-296),(570,-296)])
 b.trace('LED',10,[(570,-217.26),(737,-217.26)])
 b.trace('KEY',10,[(737,-158.04),(770,-158.04),(836,-224.04),(836,-248),(891.73,-303.73),(1138.11,-303.73)])
 for x,y in [(265,-158),(403,-190),(902,-113),(1138,-113),(65,-405),(1180,-405)]:b.via('GND',x,y)
 for r in ['C1','C2']:label(b,r,265 if r=='C1' else 403,-375)
def build(k):
 b=Board(k)
 if k=='A':led(b)
 else:
  from more import make
  make(b)
 b.index();b.output(0);b.output(1)
 return b
if __name__=='__main__':
 for k in sys.argv[1]:
  try:check(build(k))
  except Exception:
   import traceback;traceback.print_exc()
