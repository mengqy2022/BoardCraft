from native import *
from d_fix import fixed
from audit import stage
def inspect(b):
 def shape():
  p=documents(b.pcb)[-1][1];s=documents(b.page)[-1][1]
  return dict(page={t:len(records(s,t)) for t in ('COMPONENT','WIRE','LINE','RECT')},board={t:len(records(p,t)) for t in ('COMPONENT','LINE','VIA','POUR','POURED','TEARDROP','PAD_NET')},sch=json.loads((b.ev/'schematic.json').read_text('utf8'))['drc'],pcb=json.loads((b.ev/'pcb.json').read_text('utf8'))['drc'],rat=json.loads((b.ev/'pcb.json').read_text('utf8'))['rat']['total'])
 x=shape()
 write(b.ev/'before-reopen.json',x)
 with Session(b) as se:
  se.activate(1);o=se.call('const p=eda.pcb_Drc;return {cfg:await p.getCurrentRuleConfiguration(),nets:await p.getNetRules(),classes:await p.getAllNetClasses()}');write(b.ev/'native-rules.json',o);print(str(o.get('classes'))[:200])
 stage(b,False,True)
 v=shape()
 for j,f in enumerate((b.page,b.pcb)):
  r=cli('format','validate','--file',f,'--max-problems','12',strict=False)
  write(b.ev/('format'+str(j)+'.json'),r)
  print(b.name,j,r['value']['summary'],flush=True)
 f=b.out/'gif_frames'/'manifest.json'
 check=dict(time=datetime.now().astimezone().isoformat(),before=x,after=v,equal=x==v,sch_sha256=sha(b.page),pcb_sha256=sha(b.pcb),project=sha(b.path),mode=cli('mode','query'),tool='lceda-pro 4.1.128.eafc08c8',method='open --headless / invoke / check(true,false,true) / rebuildAllCopperRegions / save / getRatlines',gif_manifest_sha256=sha(f) if f.exists() else None)
 write(b.ev/'reopened.json',check)
 print(b.name,'before == after',x==v,flush=True)
if __name__=='__main__':
 for k in sys.argv[1]:
  try:inspect(fixed() if k=='F' else Board(k))
  except Exception:
   import traceback;traceback.print_exc()
