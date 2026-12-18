from bevel import *
from lettering import patch
from movie import staging,capture,render,Image
def refresh(b):
 # Re-render the edited routing sequence. Unchanged placement and schematic stay intact.
 import tempfile
 out=b.out/'gif_frames';meta=load(out/'manifest.json')
 with tempfile.TemporaryDirectory(prefix='BC_'+b.k+'_',dir=b.out) as folder:
  tmp=Path(folder);original=b.path;b.path,seq=staging(b,tmp)
  items=[v for v in seq if v['stage']=='PCB' and v['lines']>0]
  assert 0<len(items)<=7
  with Session(b) as s:
   ans=s.call(capture.replace('STEPS',dump(items)))
   for v in ans:
    i=v['index'];f=out/f'{i:02}.png';f.write_bytes(base64.b64decode(v.pop('img')))
    Image.open(f).verify();meta[i]=dict(seq[i],**v,file=f.name,sha256=sha(f))
   write(out/'manifest.json',meta)
  b.path=original
 render(b)
if __name__=='__main__':
 for k in sys.argv[1]:
  try:
   bevel(k)
   b=live(fixed() if k=='F' else Board(k))
   if k=='F':patch(k)
   elif sha(b.pcb)!=load(b.ev/'reopened.json')['pcb_sha256']:refresh(b);inspect(b)
   else:print(k,'original retained')
  except Exception:
   import traceback;traceback.print_exc()
