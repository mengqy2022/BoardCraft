#!/usr/bin/env python3
"""例子B PCB 布线器 v2：考虑最小布线距离、焊盘障碍、网络独占通道、双层分工。

与 v1 区别：
  - 焊盘（含膨胀禁区）作为障碍，同网可进入自己焊盘区
  - 线宽 10mil（规则默认），网格 20mil，要求相邻异网走线中心距 >= CHANNEL(40mil)
  - 过孔放在焊盘外扩扇出点，避免 SMD-Via 冲突
  - 顶层走信号、底层走电源；每层独立障碍表
  - 输出按网络分组的路径，供 EDA 逐网门禁验证
"""
import json, heapq, math
from pathlib import Path
from collections import defaultdict

SRC = str(Path(__file__).resolve().parents[1] / "examples/B_STM32_MinSys/evidence/PCB迭代_布局v2_回读.json")
raw = open(SRC, encoding='utf-8').read()
d = json.loads(raw[raw.find('{"ok"'):])['value']
comp = {c['pid']: c['des'] for c in d['comps']}
def des(pid):
    for k, v in comp.items():
        if pid.startswith(k): return v
    return '?'
PADS = [dict(des=des(p['pid']), num=p['num'], net=p['net'], x=p['x'], y=p['y'], layer=p['layer']) for p in d['pads']]

G = 20
X0, Y0, X1, Y1 = 140, -1460, 2260, -140
NX = int((X1 - X0) // G) + 1
NY = int((Y1 - Y0) // G) + 1
W = 10.0            # 走线线宽 mil
CHANNEL = 40.0      # 最小异网通道中心距 mil
PAD_R = 18.0        # 焊盘半宽/半高（0603 焊盘约 27x32mil，取保守）
PAD_KEEP = 24.0     # 焊盘外额外禁区（走线中心到焊盘中心 >= PAD_R+PAD_KEEP）

# 布局 v2 中心（用于扇出方向）
CENTER = {
 'J1':(215,-220),'C8':(390,-220),'U2':(620,-330),'C9':(860,-160),'C1':(870,-420),
 'Y1':(400,-700),'C5':(220,-900),'C6':(560,-900),'SW1':(330,-1080),'R3':(620,-1080),
 'C7':(330,-1260),'R1':(330,-1400),'U1':(1150,-700),'C2':(1050,-410),'C3':(1120,-980),
 'C4':(1470,-600),'U3':(1880,-620),'R2':(2050,-380),'J2':(2190,-220)}

def grid(x, y): return (int(round((x - X0) / G)), int(round((y - Y0) / G)))
def world(gx, gy): return (X0 + gx * G, Y0 + gy * G)

def fanout(p, off=42):
    cx, cy = CENTER.get(p['des'], (p['x'], p['y']))
    dx, dy = p['x'] - cx, p['y'] - cy
    L = math.hypot(dx, dy)
    if L < 1: return p['x'], p['y']
    return p['x'] + dx / L * off, p['y'] + dy / L * off

# 障碍表：owner[layer][cell] = net （同网可通过），padblock 为绝对障碍
owner = {1: {}, 2: {}}
padblk = {1: set(), 2: set()}

for p in PADS:
    if not p['net']: continue
    net, lay = p['net'], p['layer']
    layers = (1, 2) if lay == 12 else (lay,)   # 12=MULTI 通孔焊盘占两层
    gx, gy = grid(p['x'], p['y'])
    r = int(math.ceil((PAD_R + PAD_KEEP) / G))
    for a in range(-r, r + 1):
        for b in range(-r, r + 1):
            c = (gx + a, gy + b)
            if 0 <= c[0] < NX and 0 <= c[1] < NY:
                for L in layers: owner[L].setdefault(c, net)
padblk = None  # 用 owner 统一处理

def blocked(layer, gx, gy, net):
    if not (0 <= gx < NX and 0 <= gy < NY): return True
    o = owner[layer].get((gx, gy))
    return o is not None and o != net

def near_other(layer, gx, gy, net, rad=2):
    """异网走线通道隔离：附近 rad 格内不得有其他网络占用"""
    for a in range(-rad, rad + 1):
        for b in range(-rad, rad + 1):
            o = owner[layer].get((gx + a, gy + b))
            if o is not None and o != net: return True
    return False

def astar(layer, sx, sy, tx, ty, net):
    s, t = grid(sx, sy), grid(tx, ty)
    if s == t: return [s]
    openh = [(0, s)]; came = {}; g = {s: 0}
    while openh:
        _, cur = heapq.heappop(openh)
        if cur == t:
            path = [cur]
            while cur in came: cur = came[cur]; path.append(cur)
            return list(reversed(path))
        cx, cy = cur
        for dx, dy, cost in [(1,0,1),(-1,0,1),(0,1,1),(0,-1,1)]:
            nx, ny = cx + dx, cy + dy
            if blocked(layer, nx, ny, net): continue
            if near_other(layer, nx, ny, net, 2): continue
            ng = g[cur] + cost
            if (nx,ny) in g and g[(nx,ny)] <= ng: continue
            g[(nx,ny)] = ng; came[(nx,ny)] = cur
            h = abs(nx - t[0]) + abs(ny - t[1])
            heapq.heappush(openh, (ng + h, (nx, ny)))
    return None

netpads = defaultdict(list)
for p in PADS:
    if p['net'] and p['net'] != 'GND': netpads[p['net']].append(p)

# 层分工：电源网走底层，信号走顶层
POWER = {'3V3', '5V'}

def net_layer(net): return 2 if net in POWER else 1

def span(ps):
    if len(ps) < 2: return 0
    return max(math.hypot(a['x']-b['x'], a['y']-b['y']) for a in ps for b in ps)

routes = []
for net, ps in sorted(netpads.items(), key=lambda kv: -span(kv[1])):
    if len(ps) < 2: continue
    layer = net_layer(net)
    rem = list(ps); chain = [rem.pop(0)]
    while rem:
        last = chain[-1]
        nxt = min(rem, key=lambda p: math.hypot(p['x']-last['x'], p['y']-last['y']))
        rem.remove(nxt); chain.append(nxt)
    for a, b in zip(chain, chain[1:]):
        ax, ay = fanout(a); bx, by = fanout(b)
        path = astar(layer, ax, ay, bx, by, net)
        if path is None:
            routes.append({'net':net,'layer':layer,'fail':True,'from':f"{a['des']}.{a['num']}",'to':f"{b['des']}.{b['num']}"})
            continue
        pts = [[ax,ay]] + [list(world(*g)) for g in path[1:-1]] + [[bx,by]]
        simp = [pts[0]]
        for i in range(1, len(pts)-1):
            p0,p1,p2 = simp[-1], pts[i], pts[i+1]
            c1=(p1[0]-p0[0],p1[1]-p0[1]); c2=(p2[0]-p1[0],p2[1]-p1[1])
            if c1[0]*c2[1]==c1[1]*c2[0] and c1[0]*c2[0]>=0 and c1[1]*c2[1]>=0: continue
            simp.append(p1)
        simp.append(pts[-1])
        for gx,gy in path[1:-1]: owner[layer][(gx,gy)] = net
        # 端点扇出：顶层短线从焊盘到过孔/走线起点
        segs = []
        if layer == 2:
            segs.append({'net':net,'layer':1,'w':W,'pts':[[a['x'],a['y']],[ax,ay]]})
            segs.append({'net':net,'layer':1,'w':W,'pts':[[b['x'],b['y']],[bx,by]]})
        routes.append({'net':net,'layer':layer,'w':W,'pts':simp,
                       'from':f"{a['des']}.{a['num']}",'to':f"{b['des']}.{b['num']}",
                       'via_a':[round(ax,1),round(ay,1)],'via_b':[round(bx,1),round(by,1)],
                       'extra_top':segs})

out = [r for r in routes if not r.get('fail')]
json.dump(out, open(str(Path(__file__).resolve().parents[1] / "examples/B_STM32_MinSys/evidence/布线器v2_路径.json"), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
fails = [r for r in routes if r.get('fail')]
print('routes=', len(out), 'fails=', len(fails), 'segs=', sum(len(r['pts'])-1 + len(r.get('extra_top',[])) for r in out))
for f in fails: print(' FAIL', f['net'], f['from'], '->', f['to'])
for r in out[:5]: print(r['net'], 'layer', r['layer'], r['from'], '->', r['to'], 'pts=', len(r['pts']))
