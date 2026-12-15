import json,sys
sys.stdout.reconfigure(encoding='utf-8')
B='D:/workplace/workplace_Embedded/contest/BoardCraft/examples/D_0_20mA/evidence/'
# 原工程原理图网表（权威）
orig=json.load(open(B+'网表_JLCEDA.json',encoding='utf-8'))
ON={}
for uid,c in orig['components'].items():
    des=(c.get('props') or {}).get('Designator') or uid
    for pn,info in (c.get('pinInfoMap') or {}).items():
        n=(info or {}).get('net')
        ON.setdefault(n or '',[]).append(des+'.'+pn)
# 我方当前原理图网表
now=json.load(open(B+'stage3/now8.json',encoding='utf-8'))
MN={}
for k,v in now['nets'].items(): MN[k]=set(v)
pin2my={}
for k,v in MN.items():
    if k=='': continue
    for p in v: pin2my[p]=k

# 原网名 -> 我方网名（按成员）
netmap={}
unmapped=[]
for on,mem in ON.items():
    if on=='': continue
    cand=[pin2my.get(m) for m in mem if m in pin2my]
    if not cand: unmapped.append((on,sorted(mem))); continue
    # 取出现最多的
    best=max(set(cand),key=cand.count)
    netmap[on]=best
print('原网数 %d  已映射 %d  未映射 %d'%(len([k for k in ON if k]),len(netmap),len(unmapped)))
for u in unmapped: print('  未映射:',u)
# 焊盘网名表
padmap={}
for on,mem in ON.items():
    for m in mem:
        if m in pin2my: padmap[m]=netmap.get(on,pin2my[m])
json.dump({'netmap':netmap,'padmap':padmap},open(B+'stage3/net_map2.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print()
print('=== 映射表 ===')
for k in sorted(netmap): print('  %-12s -> %s'%(k,netmap[k]))
print()
print('=== 需要改网的焊盘数 ===',len(padmap))
