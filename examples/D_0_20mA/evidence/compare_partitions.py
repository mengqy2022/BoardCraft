"""Compare connectivity partitions, ignoring EDA's auto-generated $1Nxx names."""
import json, os, sys, collections
BASE = os.path.dirname(os.path.abspath(__file__))
fn = sys.argv[1] if len(sys.argv) > 1 else 'redraw_D_netlist6.json'
txt = open(os.path.join(BASE, fn), encoding='utf-8', errors='replace').read()
new = json.loads([l for l in txt.splitlines() if l.startswith('{"ok"')][-1])['value']
if isinstance(new, str): new = json.loads(new)
old = json.load(open(os.path.join(BASE, '原理图_逐脚网表与DRC.json'), encoding='utf-8'))['netlist']['components']

def pinmap(components, new_style):
    out = {}
    for c in components:
        des = c['props']['Designator'] if new_style else c['designator']
        pins = c['pinInfoMap'] if new_style else c['pins']
        if isinstance(pins, dict): pins = list(pins.values())
        for p in pins:
            out[(des, str(p.get('pin') or p.get('number')))] = p.get('net') or ''
    return out

a = pinmap(old, False)
b = pinmap(list(new['components'].values()), True)

def groups(m):
    g = collections.defaultdict(set)
    for k, net in m.items():
        if net: g[net].add(k)
    parts = {}
    for net, pins in g.items():
        parts[frozenset(pins)] = net
    return parts

ga, gb = groups(a), groups(b)
missing = [sorted(k) for k in ga if k not in gb]
extra = [sorted(k) for k in gb if k not in ga]
print('old groups', len(ga), 'new groups', len(gb))
print('missing groups', len(missing))
for g in missing[:12]: print('  OLD', len(g), g[:12])
print('extra groups', len(extra))
for g in extra[:12]: print('  NEW', len(g), g[:12])
print('identical' if not missing and not extra else 'DIFFERENT')
