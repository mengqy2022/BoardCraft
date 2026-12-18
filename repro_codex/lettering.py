from review import *
from recheck import inspect
from movie import record
def patch(k):
 b=live(fixed() if k=='F' else Board(k))
 if k=='E':
  doc=documents(b.pcb);d=doc[-1][1]
  tags={t:i for i,v in records(d,'STRING').items() for t in (v['text'],)}
  template=records(d,'STRING')[tags['GND']]
  for label in ('GND','3V3','SCL','SDA','RES DC CS BL'):
   del d['STRING',tags[label]]
  for i,name in enumerate('0V 3V CK DA RS DC CS BL'.split()):
   d['STRING',key('TFT'+name)]=dict(template,text=name,x=535.8272+100*i,y=2386)
  b.pcb.write_bytes(data(doc).encode())
 else:
  doc=documents(b.page);s=doc[-1][1]
  boxes=[(-10,834,205,565),(211,834,538,665),(211,659,538,565),(546,834,789,663),(546,657,789,565),(796,834,1182,565),(-10,559,335,200),(343,559,564,361),(343,355,564,200),(824,559,1182,200),(570,559,818,200),(-10,193,211,38),(217,193,337,38),(343,193,564,38)]
  for i,((x,y,u,w),rect,t) in enumerate(zip(boxes,records(s,'RECT').values(),records(s,'TEXT').values())):
   rect.update(dotX1=x,dotX2=u,dotY1=y,dotY2=w,strokeWidth=.5,strokeColor='#98b0bc')
   t.update(x=x+8,y=y-7,align='LEFT_TOP',fontSize=9,value=f'{i+1:02}  '+t['value'])
  ts=list(records(s,'TEXT').values())
  ts[4]['value']='05  OLED / UART 扩展'
  ts[9]['value']='10  集成芯片电流输出 / 运放'
  ts[10]['value']='11  集成芯片与反馈'
  ts[11]['value']='12  电压采集与保护'
  ts[12]['value']='13  ADC 前级'
  attrs={v['parentId']:v for v in records(s,'ATTR').values() if v['key']=='NET'}
  seen=set()
  for i,v in records(s,'LINE').items():
   w=v['lineGroup'];x,y,u,z=[v[a] for a in ('startX','startY','endX','endY')]
   if x==80 and y in [410,420,430,440]:
    v['endX']=50
    attrs[w].update(x=50,y=y,align='RIGHT_BOTTOM',fontSize=7,rotation=0)
   if x==80 and y in (380,390,400):attrs[w].update(x=50,y=y,align='RIGHT_BOTTOM',fontSize=7,rotation=0)
   if w in attrs and attrs[w].get('valueVisible'):attrs[w].update(fontSize=7)
   pair=w,tuple(sorted(((round(x,3),round(y,3)),(round(u,3),round(z,3)))))
   if pair in seen:del s['LINE',i]
   seen.add(pair)
  for v in records(s,'ATTR').values():
   if v.get('key')=='Name' and v.get('parentId') in records(s,'COMPONENT'):
    r=attr(s,'Designator').get(v['parentId']) or ''
    if r.startswith(('SW','USB','H','CN','SCREW')):v['valueVisible']=False
  b.page.write_bytes(data(doc).encode())
 v=cli('format','validate','--file',b.pcb if k=='E' else b.page,strict=False)
 print(b.name,v['value']['summary'],flush=True)
 assert not v['value']['summary']['error']
 record(k);inspect(b)
if __name__=='__main__':
 for k in sys.argv[1]:patch(k)
