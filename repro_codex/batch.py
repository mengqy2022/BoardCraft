from native import *
from design import build
from audit import stage
for k in sys.argv[1]:
 try:
  b=Board(k) if 'reuse' in sys.argv else build(k)
  if 'reuse' not in sys.argv:
   for j,f in enumerate((b.page,b.pcb)):
    res=cli('format','validate','--file',f,'--max-problems','30',strict=False)
    write(b.ev/('format'+str(j)+'.json'),res)
    print(k,j,res.get('value',{}).get('summary'),flush=True)
  stage(b,'noimport' not in sys.argv,'noimage' not in sys.argv)
 except Exception:
  import traceback;traceback.print_exc()
