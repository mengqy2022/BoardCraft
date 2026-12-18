from native import *
from audit import stage
import zipfile
b=Board('E')
snapshot=b.ev/'closed_before_sda.zip'
if not snapshot.exists():
 with zipfile.ZipFile(snapshot,'w',8) as z:
  for f in [*b.dir.rglob('*'),b.ev/'pcb.json',b.ev/'schematic.json']:
   if f.is_file():z.write(f,f.relative_to(b.out))
with zipfile.ZipFile(snapshot) as z:
 for f in [b.pcb]:f.write_bytes(z.read(f.relative_to(b.out).as_posix()))
docs=documents(b.pcb)
b.libs[1]=docs[:-1];b.p=d=docs[-1][1]
for (t,i),v in list(d.items()):
 if t in ('LINE','VIA') and v.get('netName')=='TFT_SDA' and (v['centerY']>2000 if t=='VIA' else v['startY']>2094):del d[t,i]
 if t=='POURED':del d[t,i]
b.trace('TFT_SDA',10,[(836,2480),(836,2220),(912,2144),(912,2104),(878,2070),(856,2070),(782,2144),(764,2144),(740,2120),(740,2104),(750,2094)],2)
b.via('GND',520,2150)
pwr=['+3V3','+5V','VBUS1','VBUS2','VBAT','A3V3','EXT_BAT']
d['RULE',dump(['RULE','TRACK','PWR'])]=dict(ruleState='NORMAL',ruleContext=dict(unit='mil',track=dict(isOpen=True,content=[dict(layerId=1,stroMin=10,stroDef=20,stroMax=100)])))
for n in pwr+['PWR_Class']:
 i=dump(['RULE_SELECTOR',['NET_CLASS' if n=='PWR_Class' else 'NET',n]])
 d['RULE_SELECTOR',i]=dict(ruleOrder=4,ruleKeyValue={'TRACK':['PWR',None]},copperValue={},innerPlaneValue={},parent=None)
b.output(1)
v=cli('format','validate','--file',b.pcb,'--max-problems','6',strict=False)
print(v['value']['summary'],flush=True)
stage(b,False,True)
