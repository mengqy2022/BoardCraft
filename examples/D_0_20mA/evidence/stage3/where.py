import json,sys
sys.stdout.reconfigure(encoding='utf-8')
d=json.load(open('current_nets.json',encoding='utf-8'))
N=d['nets']
targets=['U1.3','D1.2','L1.2','C1.2','C5.2','U1.5','U1.1','U1.4','U1.2','U1.6','R3.1','R4.2','L1.1','D1.1','R8.1']
for t in targets:
    hit=[k for k,v in N.items() if t in v]
    print('%-6s -> %s'%(t,hit))
print()
print('全部网及成员数:')
for k,v in sorted(N.items(), key=lambda kv:-len(kv[1])):
    print('  %-10s %3d  %s'%(k,len(v),sorted(v) if len(v)<=6 else ''))
