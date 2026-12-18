from review import *
from shapely import unary_union
def signal(b):
 d=b.p
 gnd={1:[],2:[]}
 for i,v in records(d,'POURED').items():
  pour=d['POUR',json.loads(i)[1]]
  if pour['netName']!='GND':continue
  for part in v['pourFill']:
   rings=[curve(q) for q in part['path']]
   if part['fill']:
    g=Polygon(rings[0]).buffer(0)
    for hole in rings[1:]:g=g.symmetric_difference(Polygon(hole).buffer(0))
   else:g=LineString(rings[0]).buffer(part['strokeWidth']*5)
   gnd[pour['layerId']].append(g)
 for v in tracks(d):
  if v['netName']=='GND':gnd[v['layerId']].append(LineString([(v['startX'],v['startY']),(v['endX'],v['endY'])]).buffer(v['width']*.5))
 for r,n,x,y,a,sh,l,net in refpads(b):
  if net=='GND':
   for layer in ((1,2)if l==12 else (l,)):gnd[layer].append(outline(x,y,a,sh))
 holes=[]
 for v in records(d,'VIA').values():
  g=Point(v['centerX'],v['centerY']);holes.append(g.buffer(v['holeDiameter']/2))
  if v['netName']=='GND':
   for l in [1,2]:gnd[l].append(g.buffer(v['viaDiameter']/2))
 planes={l:unary_union(gnd[l]).difference(unary_union(holes))for l in (1,2)}
 res={}
 for n in sorted(set(b.net.values())):
  if not n.startswith(('OSC','USB','UART')):continue
  segments=[];tot=gap=0
  for v in tracks(d):
   if v['netName']!=n:continue
   t=LineString([(v['startX'],v['startY']),(v['endX'],v['endY'])]);l=v['layerId']
   a=t.difference(planes[3-l]);tot+=t.length;gap+=a.length
   if a.length>.001:segments.append(dict(layer=l,gap_mm=round(a.length*.0254,4),bbox_mil=[round(f,2) for f in a.bounds]))
  res[n]=dict(all_segments_mm=round(tot*.0254,3),projection_without_gnd_mm=round(gap*.0254,3),tentative_gaps=segments)
 write(b.ev/'signal-review.json',dict(method='两层板信号线中心线投影到对面 GND 填充、导线和焊盘，扣除过孔钻孔。POURED 圆弧离散，未扣除所有异形孔，统计所有支线，投影缺口为复查线索，无法证明阻抗或高频回流。',nets=res))
 print(b.name,[(n,v['all_segments_mm'],v['projection_without_gnd_mm'])for n,v in res.items() if n.startswith('USB')])
if __name__=='__main__':
 for k in sys.argv[1]:signal(live(fixed()if k=='F'else Board(k)))
