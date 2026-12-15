# -*- coding: utf-8 -*-
import sys, json, math
sys.path.insert(0,'.')
from route_lib import Obs, lines, vias, pads
OBS=Obs()
RAT=json.load(open('ratlines.json',encoding='utf-8'))['items']
HARD=json.load(open('route_plan_hard.json',encoding='utf-8'))
HARDMAP={h['idx']:h for h in HARD}
def find_ep(x,y):
    for v in vias:
        if math.hypot(x-v['x'],y-v['y'])<=v['d']/2.0+0.5: return ('via',v)
    for p in pads:
        if abs(x-p['x'])<=p['pw']/2+0.5 and abs(y-p['y'])<=p['ph']/2+0.5: return ('pad',p)
    return (None,None)

routes=[]
for i,r in enumerate(RAT):
    net=r['net']; sx,sy=r['start']['x'],r['start']['y']; gx,gy=r['end']['x'],r['end']['y']
    if i in HARDMAP:
        h=HARDMAP[i]; layer=h['layer']; w=h['w']; path=h['path']
        path=[[sx,sy]]+path[1:-1]+[[gx,gy]] if path and len(path)>2 else [[sx,sy],[gx,gy]]
    else:
        k1,p1=find_ep(sx,sy); k2,p2=find_ep(gx,gy)
        layer = 2 if (k1=='pad' and p1['layer']==2) or (k2=='pad' and p2['layer']==2) else 1
        w=20.0
        # 选 L 形：优先水平优先
        for cand in ([(sx,sy),(sx,gy),(gx,gy)],[(sx,sy),(gx,sy),(gx,gy)]):
            if all(OBS.seg_clear(cand[j][0],cand[j][1],cand[j+1][0],cand[j+1][1],layer,net,w/2.0) for j in range(len(cand)-1)):
                path=[[round(p[0],2),round(p[1],2)] for p in cand]; break
        else:
            path=[[round(sx,2),round(sy,2)],[round(gx,2),round(gy,2)]]
    # 压缩共线
    comp=[path[0]]
    for j in range(1,len(path)-1):
        a=comp[-1]; b=path[j]; c=path[j+1]
        cr=(b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])
        if abs(cr)>1e-6: comp.append(b)
    comp.append(path[-1])
    routes.append({'net':net,'layer':layer,'w':w,'path':[[round(p[0],2),round(p[1],2)] for p in comp],
                   'len':r['length'],'idx':i})

# 校验每段间距
bad=[]
for rt in routes:
    for j in range(len(rt['path'])-1):
        x1,y1=rt['path'][j]; x2,y2=rt['path'][j+1]
        b=OBS.blockers(x1,y1,x2,y2,rt['layer'],rt['net'],rt['w']/2.0)
        if b: bad.append((rt['idx'],rt['net'],rt['layer'],j,b))
json.dump(routes,open('route_plan_all.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('补线 %d 条；间距问题 %d 处'%(len(routes),len(bad)))
for b in bad: print('   #%d %s L%d 段%d : %s'%b)

js=["// 例子D PCB 补线（23 条飞线，闭合电源网络）","const ROUTES=%s;"%json.dumps(routes,ensure_ascii=False),
 "const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];",
 "const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);",
 "await eda.dmt_EditorControl.activateDocument(TAB);",
 "const ok=[],fail=[];",
 "for(const rt of ROUTES){",
 "  try{",
 "    const flat=[];",
 "    for(const p of rt.path){ flat.push(p[0],p[1]); }",
 "    await eda.pcb_PrimitiveLine.create(flat, rt.net);",
 "    ok.push(rt.net+':'+rt.path.length);",
 "  }catch(e){ fail.push(rt.net+' #'+rt.idx+' '+String(e).slice(0,120)); }",
 "}",
 "await new Promise(r=>setTimeout(r,1500));",
 "try{ await eda.pcb_PrimitivePour.rebuildAllCopperRegions(); }catch(e){}",
 "await new Promise(r=>setTimeout(r,1200));",
 "const drc=await eda.pcb_Drc.check(true,false,true);",
 "let items=0; const det=[];",
 "for(const g of drc){ for(const it of (g.list||[])){ for(const e of (it.list||[])){ items++;",
 "  const edd=(e.explanation||{}).errData||{}; det.push({g:g.name,t:e.errorObjType,o1:edd.obj1Suffix||(e.obj1&&e.obj1.suffix),o2:edd.obj2Suffix||(e.obj2&&e.obj2.suffix),pos:edd.position}); } } }",
 "const lines2=await eda.pcb_PrimitiveLine.getAll();",
 "return {ok,fail,lines:lines2.length,drcGroups:drc.length,drcItems:items,det};"]
open('apply_fix_routes.js','w',encoding='utf-8').write('\n'.join(js))
print('生成 apply_fix_routes.js')
