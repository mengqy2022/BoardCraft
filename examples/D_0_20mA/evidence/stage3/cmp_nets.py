import json,sys
sys.stdout.reconfigure(encoding='utf-8')
cur=json.load(open('current_nets.json',encoding='utf-8'))
orig=json.load(open('orig_net_sigs.json',encoding='utf-8'))

def norm(v):
    out=set()
    for x in v:
        if isinstance(x,list): out.add(str(x[0])+'.'+str(x[1]))
        else: out.add(str(x))
    return out

C={k:norm(v) for k,v in cur['nets'].items()}
O={k:norm(v) for k,v in orig.items()}
print('原工程网数 %d，当前网数 %d'%(len(O),len(C)))

def best_match(om, exclude):
    best=None;bestsc=-1
    for cn,cm in C.items():
        if cn in exclude: continue
        sc=len(om&cm)*1000-len(om^cm)
        if sc>bestsc: bestsc=sc;best=cn
    return best

used=set(); report=[]
for on in sorted(O):
    om=O[on]
    cn=best_match(om,used)
    if cn is None: report.append((on,None,sorted(om),[],'当前无匹配')); continue
    used.add(cn); cm=C[cn]
    if om!=cm:
        report.append((on,cn,sorted(om-cm),sorted(cm-om),'成员不符'))
print('\n=== 与原工程不一致的网络 ===')
for on,cn,miss,extra,why in report:
    print(' 原 %-10s -> 当前 %-10s [%s]'%(on,cn,why))
    if miss: print('     缺少:',', '.join(miss))
    if extra: print('     多出:',', '.join(extra))
left=[k for k in C if k not in used]
print('\n=== 当前工程中多出的网络 ===')
for k in left: print('  ',k,sorted(C[k]))

# 打印关键网络对应关系
print('\n=== 网络名映射（原 -> 当前）===')
for on in sorted(O):
    cn=best_match(O[on],set())
    print('  %-12s -> %-12s %s'%(on,cn,'OK' if cn and O[on]==C.get(cn) else 'DIFF'))
