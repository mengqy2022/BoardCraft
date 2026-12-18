from publish_local import *
import posixpath
class Links(HTMLParser):
 def __init__(self):
  super().__init__();self.links=[]
 def handle_starttag(self,tag,attrs):
  self.links.extend([x for k,x in attrs if k in ('href','src','data-src') and not x.startswith('#')])
def make():
 files=[out/n for n in ('README.md','results.json','gate.json','index.html','preview.jpg')]
 exclude={'layout.json','reference.png','power-class-apply.json','before-reopen.json'}
 for b in cases2:
  validate(b)
  files += [f for f in b.dir.rglob('*') if f.is_file()]+list(b.out.glob('*.gif'))+list(b.out.glob('*.md'))+list(b.out.glob('*.json'))+list((b.out/'gif_frames').glob('*'))
  files += [f for f in b.ev.glob('*')if f.suffix in ('.png','.json','.csv') and f.name not in exclude and 'trial' not in f.name]
  assert sha(b.ev/'pcb.json')==load(b.ev/'stage-final.json')['artifacts']['pcb_drc']['sha256']
  assert load(b.ev/'gif-check.json')==json.loads(dump(artcheck(b)))
 idx={p.relative_to(root).as_posix():p for p in files}
 for n,p in idx.items():
  if p.suffix not in ('.html','.md'):continue
  content=p.read_text('utf8')
  if p.suffix=='.html':
   parser=Links();parser.feed(content);links=parser.links
  else:links=re.findall(r'\]\(([^)]+)\)',content)
  for q in links:
   f=posixpath.normpath(posixpath.join(posixpath.dirname(n),unquote(q)))
   assert f in idx,(p,q)
 zpath=out/'BoardCraft_Contest_A-E.zip'
 with ZipFile(zpath,'w',ZIP_DEFLATED,compresslevel=5) as z:
  for n,p in sorted(idx.items()):z.write(p,n)
  z.writestr('START.txt',('先阅读 repro_codex/README.md，再打开 repro_codex/index.html。请完整解压。D 原样版有 U6 地脚错网，严禁打样或上电。本包为独立参赛版学习复现，所有工程均未放行生产。').encode('utf-8-sig'))
  z.writestr('SHA256SUMS.txt','\n'.join(sha(p)+'  '+n for n,p in sorted(idx.items()))+'\n')
 with ZipFile(zpath) as z:
  assert z.testzip() is None
  for n,p in idx.items():assert hashlib.sha256(z.read(n)).hexdigest()==sha(p)
  for suffix in ('.eprj3','.esch2','.epcb2','.ecfg','.gif'):
   print(suffix,sum(n.endswith(suffix)for n in z.namelist()))
  print('verified',len(z.namelist()),zpath.stat().st_size,sha(zpath))
 (out/'BoardCraft_Contest_A-E.sha256').write_text(sha(zpath)+'  '+zpath.name+'\n')
if __name__=='__main__':make()
