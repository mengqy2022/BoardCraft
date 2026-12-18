from native import *
from PIL import Image,ImageDraw,ImageFont,ImageChops
import tempfile,math,io
def frames(b):
 for j,file in enumerate((b.page,b.pcb)):
  doc=documents(file)
  h,d=next((h,d) for h,d in doc if h['docType'] in ('PCB','SCH_PAGE'))
  objs=records(d,'COMPONENT')
  order=sorted(objs,key=lambda i:(objs[i]['x'], -objs[i]['y']))
  refs=attr(d,'Designator')
  groups=4 if b.k!='A' else 3
  visible=set()
  for m in range(groups+1):
   visible=set(order[:math.ceil(len(order)*m/groups)])
   if j==0:
    visible.update(i for i,v in objs.items() if 'Drawing-Symbol' in str(v))
   def keep(t,i,v):
    if t=='COMPONENT':return i in visible
    if t=='ATTR':return v['parentId'].split('-')[0] in visible
    if t=='PAD_NET':return json.loads(i)[1] in visible
    if t in ('POURED','POUR','WIRE','VIA','TEARDROP','STRING','LINE','DIMENSION'):return False
    return True
   partial={(t,i):v for (t,i),v in d.items() if keep(t,i,v)}
   if not m and not j and not records(partial,'RECT'):continue
   yield j,doc,h,partial,('板框与安装孔' if j else '功能分区') if not m else ('器件布局' if j else '放置元件')+f'  {m} / {groups}'
  count=4 if b.k=='A' else 6
  if j:
   def rank(n):
    if n=='GND':return 5
    if n.startswith(('USB','OSC','UART')):return 0
    if n in ('+3V3','3V3','VBUS','VCC','+5V','5V','+12V','VBAT','VBUS1','VBUS2'):return 1
    return 2
   cos=[(t,i) for (t,i),v in d.items() if t in ('LINE','VIA')]
   cos.sort(key=lambda z:(rank(d[z].get('netName','')),d[z].get('netName',''),d[z].get('startX',d[z].get('centerX',0))))
   for m in range(1,count+1):
    for a in cos[:math.ceil(m*len(cos)/count)]:partial[a]=d[a]
    yield j,doc,h,dict(partial),f'布线与过孔  {m} / {count}'
   yield j,doc,h,dict(d),'覆铜与丝印'
  else:
   wires=list(records(d,'WIRE'))
   def wx(i):return min([v['startX'] for v in records(d,'LINE').values() if v['lineGroup']==i] or [0])
   wires.sort(key=wx)
   for m in range(1,count+1):
    ids=set(wires[:math.ceil(m*len(wires)/count)])
    for (t,i),v in d.items():
     if (t=='LINE' and v['lineGroup'] in ids) or (t=='ATTR' and v['parentId'] in ids) or (t=='WIRE' and i in ids):partial[t,i]=v
    yield j,doc,h,(dict(d) if m==count else dict(partial)),f'逐组连接  {m} / {count}'
def staging(b,tmp):
 a=json.loads(b.path.read_text('utf-8-sig'))
 a.update(name=tmp.name,content='BoardCraft · CLI 分步绘制隔离工程')
 pr=a['profile']
 for name in ('boards','schematics','sheets','pcbs'):pr[name]={}
 meta=[]
 for m,(j,doc,h,d,title) in enumerate(frames(b)):
  label=f'{m:02}';uid=key(tmp.name+label);bid=key(tmp.name+'board'+label);sid=key(tmp.name+'sch'+label)
  pr['boards'][bid]=dict(uuid=bid,title='Step'+label,zIndex=m+1)
  info=dict(source='',version=str(b.t),updateTime=b.t)
  if j:
   name='PCB'+label
   pr['pcbs'][uid]=dict(uuid=uid,title=name,board=bid,parent_uuid='',**info)
   d['META','META']=dict(title=name,source='',board=bid,parent='',zIndex=None)
   dest=tmp/'pcb'/(name+'.epcb2')
  else:
   name='SCH'+label
   pr['schematics'][sid]=dict(uuid=sid,name=name,board=bid,**info)
   pr['sheets'][uid]=dict(uuid=uid,title='P1',schematic_uuid=sid,zIndex=1,**info)
   d['META','META']=dict(title='P1',source='',schematic=sid,zIndex=1)
   dest=tmp/'sch'/name/'P1.esch2';dest.parent.mkdir(exist_ok=True,parents=True)
   dest.with_name(name+'.ecfg').write_text(data([(dict(b.header('SCH','sch'),uuid=sid),{('META','META'):dict(title=name,board=bid,source='',zIndex=None)})]),encoding='utf8')
  dest.parent.mkdir(exist_ok=True,parents=True)
  txt=data([(g,a0) for g,a0 in doc if g['docType'] in ('SYMBOL','DEVICE','FOOTPRINT','BLOB')]+[(dict(h,uuid=uid),d)])
  dest.write_text(txt,encoding='utf8')
  meta.append(dict(index=m,uuid=uid,stage='PCB' if j else 'SCH',action=title,source_sha256=sha(dest),components=len(records(d,'COMPONENT')),wires=len(records(d,'WIRE')),lines=len(records(d,'LINE')),vias=len(records(d,'VIA')),pours=len(records(d,'POUR'))))
 a['default_sheet']=next(iter(pr['sheets']));a['config']['defaultSheet']=a['default_sheet']
 file=tmp/(tmp.name+'.eprj3');write(file,a)
 return file,meta
capture=r"""
const delay=ms=>new Promise(r=>setTimeout(r,ms)),e=eda.dmt_EditorControl;
let sheets,boards;for(let i=0;i<54;i++){sheets=await eda.dmt_Schematic.getAllSchematicPagesInfo();boards=await eda.dmt_Pcb.getAllPcbsInfo();if(sheets?.length>=8&&boards?.length>=9)break;await delay(450)}
const steps=STEPS,ret=[];
for(const item of steps){
 let page=(item.stage==='PCB'?boards:sheets).find(z=>z.uuid===item.uuid);
 if(!page)throw Error('missing '+item.uuid+':'+JSON.stringify([sheets[0],boards[0]]));
 let t=await e.openDocument(page.uuid);
 await Promise.race([e.waitForDocumentReady(page.uuid),delay(1000)]);await e.activateDocument(t);
 await delay(650);let b;
 for(let trial=0;trial<4;trial++){await e.zoomToAllPrimitives(t);await delay(850+trial*600);b=await e.getCurrentRenderedAreaImage(t);if(item.stage==='PCB'?b.size>18000:b.size>41000)break;}
 const a=new Uint8Array(await b.arrayBuffer());
 let s='';for(let i=0;i<a.length;i+=12000)s+=String.fromCharCode(...a.subarray(i,i+12000));
 ret.push({index:item.index,timestamp:Date.now(),tab:t,img:btoa(s)});
 await e.closeDocument(t);
}
return ret;
"""
def record(k):
 from d_fix import fixed
 b=fixed() if k=='F' else Board(k);out=b.out/'gif_frames';out.mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='BC_'+k+'_',dir=b.out) as folder:
  tmp=Path(folder);b.path,meta=staging(b,tmp)
  with Session(b) as s:
   seen=set()
   for start in range(0,len(meta),7):
    items=meta[start:start+7]
    js=capture.replace('STEPS',dump(items))
    ans=s.call(js)
    for v in ans:
     i=v['index'];f=out/f'{i:02}.png';f.write_bytes(base64.b64decode(v.pop('img')))
     im=Image.open(f);im.verify()
     meta[i].update(v,file=f.name,sha256=sha(f))
     if sha(f) in seen:print('duplicate!',i)
     seen.add(sha(f))
    print(k,'captured',start+len(items),len(meta),flush=True)
    write(out/'manifest.json',meta)
  if len(seen)!=len(meta):raise ValueError('Repeated render')
 render(b)
def render(b):
 out=b.out/'gif_frames';meta=json.loads((out/'manifest.json').read_text('utf8'))
 fonts=[ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if i else '')+'.ttc',n) for i,n in [(1,24),(1,20),(0,17),(1,18)]]
 title={'A':'5 V 按键指示灯','B':'STM32F103 最小系统','C':'GD32E230 双层开发板','D':'0–20 mA 电流输出','E':'STM32G474 开发板'}[b.k]
 if b.name.endswith('U6_GND'):title+='   /   U6 接地修正'
 elif b.k=='D':title+='   /   原图错网 · 禁止上电'
 for kind in ['SCH','PCB','ALL']:
  fs=[];dur=[]
  batch=[v for v in meta if kind in ('ALL',v['stage'])]
  for i,v in enumerate(batch):
   im=Image.open(out/v['file']).convert('RGB')
   p=v['stage']=='PCB';bg='#091820' if p else '#f7f8f5'
   canvas=Image.new('RGB',(1120,820),bg);draw=ImageDraw.Draw(canvas)
   if p:
    im=im.crop((21,21,im.width-1,im.height-1))
    w,h=im.size
    if b.k in 'ABCD':
     margin={'A':.28,'B':.09,'C':.14,'D':.18}[b.k]
     im=im.crop((0,int(h*margin),w,int(h*(1-margin))))
    elif b.k=='E':im=im.crop((int(w*.14),0,int(w*.88),h))
   k=min(1100/im.width,682/im.height)
   im=im.resize((int(im.width*k),int(im.height*k)),Image.Resampling.LANCZOS)
   canvas.paste(im,((1120-im.width)//2,75+(682-im.height)//2))
   draw.rectangle((0,0,1120,65),fill='#0d2939')
   draw.text((28,15),'BoardCraft     /     '+b.k+'    '+title,font=fonts[0],fill='#f5fafb')
   draw.text((1092,33),('PCB     ' if p else '原理图     ')+v['action'],font=fonts[1],fill='#67e2cd',anchor='rm')
   draw.rectangle((0,766,1120,820),fill='#0d2939')
   draw.text((28,791),f"{i+1:02}  /  {len(batch):02}",font=fonts[3],fill='white',anchor='lm')
   draw.rectangle((163,789,496,794),fill='#355361');draw.rectangle((163,789,163+int(333*(i+1)/len(batch)),794),fill='#67e2cd')
   info=(f"器件  {v['components']}     线段  {v['lines']}     过孔  {v['vias']}     铺铜  {v['pours']}" if p else f"导线组  {v['wires']}")
   draw.text((1092,791),info,font=fonts[2],fill='white',anchor='rm')
   fs.append(canvas.quantize(colors=240,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE));dur.append(2400 if i+1==len(batch) or batch[i+1]['stage']!=v['stage'] else 820)
  fs[0].save(b.out/(b.k+'_'+kind+'.gif'),save_all=True,append_images=fs[1:],duration=dur,loop=0,disposal=2,optimize=False)
if __name__=='__main__':
 for k in sys.argv[1]:
  try:record(k)
  except Exception:
   import traceback;traceback.print_exc()
