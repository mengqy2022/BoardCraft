from native import *
def stage(b,update=True,photos=True):
 with Session(b) as se:
  for j in [0,1]:
   se.activate(j)
   js="""const sleep=ms=>new Promise(r=>setTimeout(r,ms));
   const read=async s=>{const t=typeof s==='string'?JSON.parse(s):s; const a={};for(const [uid,c] of Object.entries(t.components)){a[c.props.Designator]={uid,pins:Object.fromEntries(Object.entries(c.pinInfoMap||{}).map(([k,p])=>[k,p.net||""]))}}return a};"""
   if j:js+="""
   const before=await read(await eda.pcb_Net.getNetlist());let imported=null;
   if(UPDATE){imported=await eda.pcb_Document.importChanges(undefined,true);await sleep(1300);}
   await eda.pcb_PrimitivePour.rebuildAllCopperRegions();await sleep(1200);
   await eda.pcb_Document.save();await sleep(600);
   const pins=await read(await eda.pcb_Net.getNetlist()),drc=await eda.pcb_Drc.check(true,false,true);
   await eda.pcb_Document.startCalculatingRatline();await sleep(800);const rat=await eda.pcb_Document.getRatlines();
   return {drc,rat,pins,imported,before,components:(await eda.pcb_PrimitiveComponent.getAll()).length,lines:(await eda.pcb_PrimitiveLine.getAll()).length,via:(await eda.pcb_PrimitiveVia.getAll()).length};
   """.replace('UPDATE',dump(update))
   else:js+="""
   await eda.sch_Document.waitForAllDocsConsistent();
   const pins=await read(await eda.sch_Netlist.getNetlist('JLCEDA')),drc=await eda.sch_Drc.check(true,false,true);
   return {drc,pins,components:(await eda.sch_PrimitiveComponent.getAll()).length,wire:(await eda.sch_PrimitiveWire.getAll()).length};
   """
   o=se.call(js);name=('schematic','pcb')[j];write(b.ev/(name+'.json'),o)
   print(b.k,name,'drc',collections.Counter(d.get('rule',d.get('name')) for d in o['drc']),[(d.get('name'),d.get('count')) for d in o['drc'] if d.get('count')],str(o.get('rat',{}))[:90],flush=True)
   if photos:se.snap(b.ev/(name+'.png'))
   if not j:
    sch=o['pins']
    result=cli('invoke','--session',se.sid,'--code-file',root/'tools/check_sch_netname_uniqueness.js','--args',dump(dict(tabId=se.tab)),'--timeout','105000')
    write(b.ev/'names.json',result)
   else:
    def nets(c):
     return {(r,n):v for r,p in c.items() for n,v in p['pins'].items() if v}
    def diff(a,c):
     return [(r,n,a.get((r,n)),c.get((r,n))) for r,n in sorted(set(a)|set(c)) if a.get((r,n))!=c.get((r,n))]
    diffs={k:diff(nets(sch),nets(o[k])) for k in ('before','pins')}
    print('diff',str(diffs)[:280],flush=True)
    write(b.ev/'diff.json',diffs)
if __name__=='__main__':
 for k in sys.argv[1]:
  try:stage(Board(k),'noimport' not in sys.argv,'noimage' not in sys.argv)
  except Exception:
   import traceback;traceback.print_exc()
