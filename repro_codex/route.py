from native import *
from design import build
def route(k):
 b=build(k);e=k=='E'
 args=['0 0 1772 2756' if e else '100 -1500 2300 -100']
 if e:
  for pad in records(b.p,'PAD').values():args.append(f"_ NPTH {pad['centerX']} {pad['centerY']} 140 140 1 9 10")
  for r in ['USB1','USB2','U7']:
   c=b.p['COMPONENT',b.refs[r]];f=b.lib[attr(b.p,'Footprint')[b.refs[r]]]
   for v in records(f,'FILL').values():
    if v['layerId']!=12:continue
    path=v['path'];_,x,y,rad=path[0] if isinstance(path[0],list) else path
    x,y=pos(c,x,y);args.append(f"_ NPTH {x} {y} {2*rad+12} {2*rad+12} 1 9 10")
 for r,p,x,y,a,shape,l,n in b.pads():
  w,h=shape['width'],shape['height']
  if a%180:w,h=h,w
  name=n or '_'
  pri=0 if n.startswith('OSC') else 1 if n.startswith(('UART','USB')) else 4 if n in ('+5V','+3V3','GND','3V3','5V') else 3
  width=20 if n in ('5V','+5V','VBUS1','VBUS2') else 10
  args.append(f'{name} {r}.{p} {x} {y} {w} {h} {int(l==12)} {pri} {width}')
 f=b.ev/'router.in';f.write_text('\n'.join(args),encoding='utf8')
 p=subprocess.run([root/'repro_codex/router.exe'],input=f.read_bytes(),capture_output=True,timeout=480)
 print(k,p.returncode,p.stderr.decode()[-460:],flush=True);p.check_returncode()
 (b.ev/'routes.txt').write_bytes(p.stdout);(b.ev/'route.log').write_bytes(p.stderr)
 for line in p.stdout.decode().splitlines():
  n,*ns=line.split();w,l,x,y,u,v=map(int,ns)
  if w:b.trace(n,w,[(x,y),(u,v)],l)
  else:b.via(n,x,y)
 if k=='B':
  for i,v in records(b.p,'LINE').items():
   if v['netName']=='3V3' and (v['startX'],v['startY']) in [(1180,-940),(1184,-944),(1184,-960),(1160,-984),(1160,-986)]:del b.p['LINE',i]
  b.trace('3V3',10,[(1180,-940),(1198,-958),(1198,-992),(1182,-1008)])
  b.trace('GND',10,[(1160,-908),(1160,-958),(1164,-962)]);b.via('GND',1164,-962)
 b.output(1)
if __name__=='__main__':
 for k in sys.argv[1]:route(k)
