from review import *
from PIL import Image,ImageSequence
from collections import Counter
import csv
sys.path.insert(0,str(root/'tools'))
from d_readonly_source import require,NAME_MAP
standards=root.parent.parent/'engineering'
def rule_gate():
 p=standards/'tools/check_pcb_rule_gate.py'
 r=subprocess.run([sys.executable,p],capture_output=True,encoding='utf8',cwd=standards.parent)
 result=dict(command='python engineering/tools/check_pcb_rule_gate.py',time=datetime.now().astimezone().isoformat(),exit_code=r.returncode,output=r.stdout+r.stderr,sha256=sha(p),standards={s.name:sha(s) for s in (standards/'standards').glob('PCB*.md')})
 write(root/'repro_codex/gate.json',result)
 return result
def role(r):
 return {'J':'接口','C':'电容','U':'芯片或模块','LED':'指示灯','R':'电阻','SW':'开关','H':'排针','X':'晶体','Y':'晶体','LDO':'线性稳压','USB':'USB 插座','Q':'晶体管','D':'二极管','CN':'接线端子','L':'电感','P':'显示接口','BUZZER':'蜂鸣器','SCREW':'机械孔'}[re.sub('[0-9]+','',r)]
def cls(k,n):
 if n in GROUND:return 'ground'
 if n in POWER:return 'power'
 if n.startswith('USB'):return 'differential'
 if n.startswith('OSC'):return 'crystal'
 if n.startswith(('SPI_','TFT_','SWCLK','SWDIO')) or 'SW' in n:return 'high_speed'
 if k=='D' and n=='$1N18':return 'switching_power'
 if n in ('IN-','IN+','GP_FB','VREF+') or k=='D' and (n.startswith('$1N') and n not in ('$1N6','$1N8') or n in ('PA3','PA4','PA5')):return 'analog'
 return 'low_speed'
def corners(d):
 points=collections.defaultdict(list);out=[]
 for v in tracks(d):
  x,y,u,w=[v[k]for k in ('startX','startY','endX','endY')]
  for a,t,c,h in [(x,y,u,w),(u,w,x,y)]:points[v['netName'],v['layerId'],a,t].append((c-a,h-t))
 for key0,vecs in points.items():
  if len(vecs)==2:
   (a,b),(x,y)=vecs
   if abs(a*x+b*y)<.00001:out.append(key0)
 return out
def artcheck(b):
 mf=b.out/'gif_frames/manifest.json';data=load(mf)
 assert all(sha(mf.parent/v['file'])==v['sha256'] for v in data)
 a={}
 for suff in ('SCH','PCB','ALL'):
  p=b.out/(b.k+'_'+suff+'.gif');u=Image.open(p)
  hs=[hashlib.sha256(im.convert('RGB').tobytes()).hexdigest() for im in ImageSequence.Iterator(u)]
  expected=sum(suff in ('ALL',v['stage']) for v in data)
  assert len(hs)==len(set(hs))==expected
  a[suff]=dict(frames=len(hs),resolution=u.size,unique=len(set(hs)),gif_sha256=sha(p),decoded_sha256=hs)
 assert len({v['sha256'] for v in data})==len(data)
 assert data[-1]['vias']==len(records(b.p,'VIA')) and data[-1]['lines']==len(records(b.p,'LINE'))
 assert [v for v in data if v['stage']=='SCH'][-1]['wires']==len(records(b.s,'WIRE'))
 return a
def summary(b,gate):
 d=b.p;s=b.s;k=b.k;ev=b.ev
 get=lambda n:load(ev/(n+'.json'))
 sch=get('schematic');pcb=get('pcb');reop=get('reopened')
 a=met(d);base=met(b.raw[1]);refs=attr(d,'Designator')
 allnets=collections.defaultdict(list)
 def pinmap(o):return {r+'.'+str(i):q for r,v in o['pins'].items() for i,q in v['pins'].items()}
 pins=pinmap(sch);pp=pinmap(pcb)
 for pin,net in pins.items():
  if net:allnets[net].append(pin)
 diff={n:[pins.get(n),pp.get(n)] for n in set(pins)|set(pp) if (pins.get(n) or '')!=(pp.get(n) or '')}
 assert not diff and not get('diff')['pins'] and not pcb['drc'] and not pcb['rat']['total']
 assert set(allnets)==set(b.net.values())-{''}
 assert get('names')['pass'] and get('names')['wireCount']==len(records(s,'WIRE'))
 assert not any(v['type']!='warn' for v in sch['drc'])
 assert all(get('format'+str(j))['value']['summary']['error']==0 for j in (0,1))
 assert reop['pcb_sha256']==sha(b.pcb) and reop['sch_sha256']==sha(b.page) and reop['project']==sha(b.path) and reop['equal'] and reop['gif_manifest_sha256']==sha(b.out/'gif_frames/manifest.json'),b.name
 first=get('first_pass')['result'];assert not first['drc'] and first['rat']['total']==0 and a['tears']>0
 rects=[box(v['dotX1'],v['dotY1'],v['dotX2'],v['dotY2']) for v in records(s,'RECT').values()]
 blocks=[v['value'] for v in records(s,'TEXT').values()]
 overlap=[(i,j)for (i,p),(j,q) in itertools.combinations(enumerate(rects),2) if p.intersection(q).area>0]
 assert not overlap
 geo=geometry(b);write(ev/'geometry.json',geo)
 comps=[]
 for i,c in records(d,'COMPONENT').items():
  r=refs[i];m=json.loads(c.get('attrs',{}).get('DeviceName','{}') or '{}')
  comps.append(dict(ref=r,role=role(r),part=m.get('name'),evidence='PCB1.epcb2 / COMPONENT '+i,layer=c['layerId'],xy_mm=[round(c[u]*.0254,4)for u in ('x','y')],rotation=c['angle']%360,locked=c['locked']))
 items=[]
 for n in sorted(allnets):
  segments=[v for v in tracks(d) if v['netName']==n]
  items.append(dict(name=n,**{'class':cls(k,n)},evidence='schematic.json ↔ pcb.json / '+', '.join(allnets[n]),pins=allnets[n],vias=sum(v['netName']==n for v in records(d,'VIA').values()),line_mm=round(sum(hypot(v['endX']-v['startX'],v['endY']-v['startY']) for v in segments)*.0254,3),layers=sorted(set(v['layerId']for v in segments)),widths_mil=dict(Counter(v['width']for v in segments))))
 ft={t:dict(state='present' if any(r['class']==t for r in items) or t=='high_speed' and k!='A' or t=='analog' and k!='A' else 'absent',evidence='inventory.json / '+', '.join([r['name'] for r in items if r['class']==t] or (['USB 及边沿待核'] if t=='high_speed' and k!='A' else ['MCU 模拟供电'] if t=='analog' and k!='A' else ['逐器件/接口/网络初筛，无专项对象']))) for t in route_rules.FEATURES}
 inv=dict(project=b.name,revision=sha(b.pcb)[:16],source_sha256=sha(b.pcb),schematic_sha256=sha(b.page),layers=a['layers'],components=comps,nets=items,features=ft,unverified=['通用 GPIO 实际边沿、外设负载、外接线缆及供电电流','板厂成品叠层、阻抗、装配、样机验证'])
 write(ev/'inventory.json',inv)
 plans={u:route_rules.select(inv,u)for u in ['schematic','layout','routing','final']}
 absent=sorted({f for p in plans.values() for g in p['modules'].values() for f in g.get('references',[]) if not (root/f).exists()})
 plan=dict(skill='boardcraft-contest',version='1.0.0',stage_plans=plans,coverage={u:route_rules.validate_plan(v,inv,b.pcb) for u,v in plans.items()},available_contest_references={f.name:sha(f)for f in (root/'references').glob('*.md') if f.name in ['task-routing-lite.md','power-ground.md','verification.md','schematic-style.md','evidence-loop.md','eda-cli-driving.md','cert-exam-rules.md']},unbundled_profile_references=absent,scope='参赛版规则分类。CERT 专用参数仅用于 E。缺少的索引文件不视作已读，工作区规范独立核验。')
 write(ev/'rules.json',plan)
 assert not any(plan['coverage'].values())
 movies=artcheck(b)
 write(ev/'gif-check.json',movies)
 other=Counter(v['rule']for v in sch['drc'])
 power=get('native-rules')
 summary=dict(name=b.name,current=a,workbuddy=base,workbuddy_source={src(k,j).name:sha(src(k,j))for j in (0,1)},pin_count=len(pins),connected_pins=sum(bool(v)for v in pins.values()),NC=sum(not v for v in pins.values()),wire_groups=len(records(s,'WIRE')),boxes=len(rects),overlap=overlap,titles=blocks,sch_errors=0,sch_warnings=other,one_pin_nets=[n for n,p in allnets.items() if len(p)==1],sch_pcb_diff=diff,extra_empty_pcb_pins=sorted(set(pp)-set(pins)),pcb_drc=pcb['drc'],rat=pcb['rat']['total'],image_frames=movies['ALL']['frames'],outline=[v for v in records(d,'POLY').values() if v['layerId']==11],mounts=list(records(d,'PAD').values()),class_members=power['classes'],corners_to_review=corners(d),nets_of_interest=[v for v in items if v['class'] in ('differential','crystal','power','ground') or v['name'].startswith('UART')],min_via_mil=[min(v[a] for v in records(d,'VIA').values()) for a in ('viaDiameter','holeDiameter')],silk=[v for v in records(d,'STRING').values()],layer_map=[(v['layerId'],v['layerType']) for v in copper(d)],pin_conflict=geo['pin_net_conflict'],screened_physical_pads=geo['pad_count'],source_sha256=inv['source_sha256'])
 if k=='D':
  old=b.out if b.name.endswith('Codex') else b.out.parent
  folder=old.parent/'evidence';raw=json.loads(load(require('raw_schematic.json'))['value']['nl'])['components']
  expected={v['props']['Designator']+'.'+n:(p['net'] or '') for v in raw.values() for n,p in v['pinInfoMap'].items()}
  rawpcb=load(require('raw_pcb.json'))['value']
  summary['vs_original']={pin:[expected.get(pin),pins.get(pin)] for pin in sorted(set(expected)|set(pins)) if expected.get(pin)!=pins.get(pin)}
  summary['placement_changes']=[v['designator']for v in rawpcb['comps'] if hypot(v['x']-d['COMPONENT',b.refs[v['designator']]]['x'],v['y']-d['COMPONENT',b.refs[v['designator']]]['y'])>.01]
  summary['source_7']=raw[next(i for i,v in raw.items() if v['props']['Designator']=='U6')]['pinInfoMap']['7']
  src=lambda n: require(n) if n in NAME_MAP else folder/n
  summary['source_files']={n:sha(src(n)) for n in ['raw_schematic.json','raw_pcb.json','原理图_逐脚网表与DRC.json','PCB_统计与DRC.json','raw_source_sch_primitives.json','网表_JLCEDA.json','网表_Protel2.net'] if src(n).exists()}
 if k=='E':
  assert a['layers']==2 and not other
  assert all(t['vias']<=2 for t in items if t['class'] not in ('power','ground'))
  assert all(t['layers']==[1] and t['vias']==0 for t in summary['nets_of_interest'] if t['name'].startswith(('OSC','USB','UART')))
  assert all(t['layer']==1 for t in comps)
  assert all(p['locked'] and not p['plated'] for p in summary['mounts'])
  assert sorted(power['classes'][0]['nets'])==sorted(['+3V3','+5V','VBUS1','VBUS2','VBAT','A3V3','EXT_BAT'])
  assert next(p for p in power['nets'] if p['name']=='PWR_Class')['Track']=='PWR'
  summary['PWR']=power['cfg']['config']['Physics']['Track']['PWR']
  summary['baseline_drc']=json.loads(next(x for x in (b.out.parent/'evidence/最终PCB核验.json').read_text('utf-8-sig').splitlines() if x.startswith('{"ok"')))['value']
 write(ev/'summary.json',summary)
 write(ev/'gate.json',dict(gate,project=b.name,pcb_sha256=sha(b.pcb)))
 print(b.name,summary['pin_count'],a['lines'],a['vias'],a['tears'],len(summary['corners_to_review']),summary['pin_conflict'],len(geo['disconnected_approx']),summary.get('vs_original'),summary.get('placement_changes'),flush=True)
 with (ev/'nets.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['网络','用途初筛','引脚','走线层','分段线宽 mil / 数量','过孔','铜线总长 mm'])
  for t in items:w.writerow([t['name'],t['class'],' '.join(t['pins']),str(t['layers']),str(t['widths_mil']),t['vias'],t['line_mm']])
 return summary
if __name__=='__main__':
 gate=rule_gate()
 for k in sys.argv[1]:summary(live(fixed() if k=='F' else Board(k)),gate)
