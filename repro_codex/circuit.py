from native import *
from design import clear_s,clear_p,label
from more import assign
def setnets(b,r,names):
 for n,v in enumerate(names.split(),1):
  assert (r,str(n)) in b.net,(r,n)
  b.net[r,str(n)]='' if v=='-' else v
def repl(b,r,source,ref):
 i=b.srefs[r];j=b.refs[r]
 old=attr(b.s,'Device')[i];new=attr(source.s,'Device')[source.srefs[ref]]
 a=source.lib[new]['META','META']['attributes']
 dev=copy.deepcopy(b.lib[old]);meta=dev['META','META'];orig=meta['attributes']
 newid=key('BC_B_'+a['Supplier Part'])
 meta['attributes']={**a,**{k:orig[k] for k in ('Symbol','Footprint','3D Model','3D Model Title','3D Model Transform') if k in orig}}
 meta['title']=a['Manufacturer Part'];meta['source']=source.lib[new]['META','META']['source']
 if newid not in b.lib:
  b.lib[newid]=dev
  for lib in b.libs:
   h=next(h for h,d in lib if h['uuid']==old)
   lib.append((dict(h,uuid=newid),dev))
 for t in (b.s,b.p):
  for v in records(t,'ATTR').values():
   if v['parentId'] not in (i,j):continue
   if v['key']=='Device':v['value']=newid
   elif v['key'] in a and v['key'] not in ('Footprint','Symbol','Name','Designator','Unique ID','3D Model','3D Model Title','3D Model Transform'):v['value']=a[v['key']]
 b.p['COMPONENT',j]['attrs']['DeviceName']=dump(dict(name=meta['title'],source='',uuid=newid))
def snets(b):
 if b.k=='B':
  for r,v in [('C9','3V3 GND'),('R3','3V3 NRST'),('SW1','NRST NRST GND GND')]:setnets(b,r,v)
  c=Board('C')
  for r in ('C5','C6'):repl(b,r,c,'C13')
  repl(b,'R3',c,'R4')
  return
 for pin in b.net:b.net[pin]=''
 for r,v in {
 'U1':'GND +5V VBUS1','U2':'GND +5V VBUS2','U3':'GND +3V3 +5V +3V3',
 'U4':'SPI_CS SPI_MISO +3V3 GND SPI_MOSI SPI_CLK +3V3 +3V3',
 'U5':'''VBAT - OSC32_IN OSC32_OUT OSC_IN OSC_OUT NRST TFT_BLK TFT_CS TFT_DC TFT_RES PA0 PA1 PA2 GND +3V3
 PA3 PA4 TFT_SCL PA6 TFT_SDA PC4 PC5 PB0 PB1 PB2 AGND VREF+ A3V3 PB10 GND +3V3
 PB11 PB12 PB13 PB14 PB15 PC6 PC7 PC8 PC9 LED UART_RXD UART_TXD USB_DM USB_DP GND +3V3
 SWDIO SWCLK SPI_CS SPI_MISO SPI_CLK SPI_MOSI - PB3 PB4 BUZZER EC_A BOOT0 EC_S EC_B GND +3V3''',
 'U6':'USB_D+ USB_D- GND - +3V3 UART_TXD UART_RXD +3V3','U7':'GND GND GND GND GND GND',
 'H1':'''EXT_BAT EXT_BAT PA0 PA1 PA2 PA3 PA4 PA6 PC4 PC5 PB0 PB1 PB2 VREF+ A3V3 A3V3 AGND AGND PB3 PB4 PB10 PB11 PB12 PB13 PB14 PB15 PC6 PC7 PC8 PC9 SWDIO SWCLK GND GND +3V3 +3V3 GND GND +5V +5V''',
 'P1':'GND +3V3 TFT_SCL TFT_SDA TFT_RES TFT_DC TFT_CS TFT_BLK',
 'SW1':'+3V3 +3V3 BOOT0 BOOT0','SW2':'GND GND NRST NRST','SW3':'+3V3 +3V3 PA0 PA0',
 'X1':'OSC_IN GND OSC_OUT GND','X2':'OSC32_IN OSC32_OUT','BUZZER1':'+3V3 BUZ_K -','D2':'+3V3 BUZ_K','D1':'+3V3 EXT_BAT VBAT',
 'Q1':'BUZ_B GND BUZ_K','LED1':'GND PWR_A','LED2':'GND LED_A',
 'R1':'CC1_B GND','R2':'CC1_A GND','R3':'CC2_B GND','R4':'CC2_A GND',
 'R5':'+3V3 SPI_CS','R6':'+3V3 PWR_A','R7':'LED LED_A','R8':'+3V3 NRST','R9':'BOOT0 GND','R10':'PA0 GND','R11':'+3V3 A3V3','R12':'GND AGND','R13':'BUZZER BUZ_B','R14':'BUZ_B GND','R15':'BUZ_K GND'
 }.items():setnets(b,r,v)
 for j,n in enumerate('+5V +3V3 +3V3 A3V3 +3V3 +3V3 +3V3 +3V3 VBAT +3V3 +3V3 NRST +3V3 EC_A EC_S EC_B OSC_IN OSC_OUT OSC32_IN OSC32_OUT'.split(),1):setnets(b,'C'+str(j),n+(' AGND' if j==4 else ' GND'))
 for j in ('1','2'):
  p,m=('USB_DP','USB_DM') if j=='1' else ('USB_D+','USB_D-')
  for pin,n in {'A1B12':'GND','B1A12':'GND','13':'GND','14':'GND','A4B9':'VBUS'+j,'B4A9':'VBUS'+j,'A5':'CC'+j+'_A','B5':'CC'+j+'_B','A6':p,'B6':p,'A7':m,'B7':m}.items():b.net['USB'+j,pin]=n
 for p,n in [('A','EC_A'),('S','EC_S'),('B','EC_B'),('C','GND')]:b.net['U7',p]=n
def ldo(b):
 i=attr(b.s,'Symbol')[b.srefs['U3']]
 for lib in b.libs:
  for h,d in lib:
   if h['uuid']!=i:continue
   rect=next(iter(records(d,'RECT').values()));rect.update(dotX1=-50,dotX2=50,dotY1=25,dotY2=-25)
   for pid,n in attr(d,'Pin Number').items():
    x,y,a={'1':(0,-35,90),'2':(60,0,180),'3':(-60,0,0),'4':(60,15,180)}[n]
    d['PIN',pid].update(x=x,y=y,rotation=a)
    for v in records(d,'ATTR').values():
     if v.get('parentId')!=pid:continue
     nm=v['key']=='Pin Name'
     if v['key'] not in ('Pin Name','Pin Number'):continue
     if n=='1':v.update(x=0 if nm else -4,y=-20 if nm else -28,rotation=0,align='CENTER_MIDDLE')
     else:v.update(x=(46 if nm else 55)*(1 if x>0 else -1),y=y+1,rotation=0,align=('RIGHT_BOTTOM' if x>0 else 'LEFT_BOTTOM') if nm else 'CENTER_BOTTOM')
   for v in records(d,'ELLIPSE').values():v.update(centerX=-43,centerY=18)
def draw(b):
 clear_s(b)
 for (t,i),v in list(b.s.items()):
  if t=='COMPONENT' and i not in b.srefs.values() or t=='ATTR' and v.get('parentId') not in b.srefs.values():del b.s[t,i]
 if b.k=='E':ldo(b)
 idx=0
 def group(title,x,y,w,h,parts):
  nonlocal idx
  b.box(title,x,y,w,h)
  for part in parts.split():
   r,dx,dy=part.split(':')
   b.shift(r,x+int(dx),y-int(dy),0);i=b.srefs[r];idx+=1
   for v in records(b.s,'ATTR').values():
    if v.get('parentId')==i and v['key'] in ('Name','Designator'):
     v['fontSize']=9
     if v['key']=='Name' and r.startswith(('SW','J','H','P','USB','LED')):v['valueVisible']=False
     if r=='U3' and b.k=='E':v.update(x=x+int(dx),y=y-int(dy)+(48 if v['key']=='Designator' else 34),align='CENTER_MIDDLE')
 if b.k=='B':
  group('01   5 V 输入与 3.3 V 稳压',0,820,510,260,'J1:90:95 C8:105:195 U2:295:130 C9:415:195')
  group('02   8 MHz 外部时钟',0,550,510,230,'Y1:255:90 C5:130:175 C6:380:175')
  group('03   复位与启动模式',0,310,510,260,'R3:135:110 C7:135:200 SW1:370:110 R1:370:200')
  group('04   STM32F103C8T6  /  电源旁路',520,820,450,770,'U1:220:240 C1:105:485 C2:330:485 C3:105:595 C4:330:595')
  group('05   SWD  /  UART 桥与 USB 预留',980,820,390,770,'J2:195:135 U3:195:350 R2:195:590')
 else:
  group('01   USB  /  MCU',0,1270,340,270,'USB1:110:150 R1:260:90 R2:260:210')
  group('02   USB  /  UART',350,1270,340,270,'USB2:110:150 R3:260:90 R4:260:210')
  group('03   防倒灌',700,1270,230,270,'U1:115:90 U2:115:200')
  group('04   LDO 稳压',940,1270,400,270,'U3:200:100 C1:95:210 C2:305:210')
  group('05   SPI Flash',1350,1270,450,270,'U4:235:120 R5:95:210 C3:345:210')
  group('06   MCU 与去耦  /  C5–C8 对应 16、32、48、64 脚',0,990,520,650,'U5:255:240 C4:85:485 C5:260:485 C6:435:485 C7:85:550 C8:260:550 C9:435:550 D1:250:605')
  group('07   USB 转串口',530,990,390,300,'U6:195:125 C10:90:235 C11:295:235')
  group('08   LED 指示',930,990,320,300,'R6:85:105 LED1:235:105 R7:85:225 LED2:235:225')
  group('09   屏幕接口',1260,990,210,300,'P1:120:155')
  group('10   扩展排针',1480,990,320,650,'H1:160:310')
  group('11   上拉与模拟电源',530,680,390,340,'R8:90:100 R9:290:100 R10:90:190 C12:290:190 R11:90:275 R12:290:275')
  group('12   功能按键',930,680,540,130,'SW1:95:80 SW2:270:80 SW3:445:80')
  group('13   蜂鸣器驱动',930,540,540,200,'BUZZER1:445:85 R13:85:85 Q1:265:85 D2:445:155 R14:85:155 R15:265:155 C13:365:45')
  group('14   HSE 8 MHz  /  LSE 32.768 kHz',0,330,600,310,'X1:155:110 C17:80:230 C18:225:230 X2:455:110 C19:380:230 C20:525:230')
  group('15   旋转编码器',610,330,580,310,'U7:290:100 C14:105:240 C15:290:240 C16:475:240')
  group('16   M3 安装孔',1200,330,600,310,'')
  for j in range(4):b.s['TEXT',key('hole'+str(j))]=dict(templates()[1],value='SCREW'+str(j+1)+'   M3',color='#38576b',fillColor=None,x=1280+j%2*250,y=235-j//2*110)
 assert len(b.refs)==idx,(len(b.refs),idx)
 nc=next(v for v in records(get('E'),'ATTR').values() if v['key']=='NO_CONNECT')
 for r,i in b.srefs.items():
  for n,(pid,x,y,a,fn) in b.pins(r).items():
   net=b.net[r,n];idx+=1
   if not net:
    b.s['ATTR',key(r+n+'NC')]=dict(nc,parentId=i+'-'+pid,x=x,y=y,zIndex=idx)
   else:
    dx,dy=rot(-20,0,a)
    b.wire(net,[(x,y),(x+dx,y+dy)],idx)
    v=next(reversed(b.s.values()))
    if a%180:v['rotation']=90;v['align']='RIGHT_BOTTOM' if dy<0 else 'LEFT_BOTTOM'
    v['fontSize']=7
def create(b):
 snets(b);draw(b);assign(b);clear_p(b)
 from layout import place
 place(b)
