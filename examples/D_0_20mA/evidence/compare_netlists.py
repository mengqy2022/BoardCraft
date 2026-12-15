import json, os, collections, sys
BASE = os.path.dirname(os.path.abspath(__file__))
fn = sys.argv[1] if len(sys.argv) > 1 else 'redraw_D_netlist.json'
raw_txt = open(os.path.join(BASE, fn), encoding='utf-8', errors='replace').read()
new = json.loads([l for l in raw_txt.splitlines() if l.startswith('{"ok"')][-1])['value']
if isinstance(new, str):
    new = json.loads(new)
old = json.load(open(os.path.join(BASE, '原理图_逐脚网表与DRC.json'), encoding='utf-8'))['netlist']['components']

def flatten(components):
    out = {}
    for c in components:
        des = c.get('designator') or c.get('props', {}).get('Designator')
        pins = c.get('pins') or c.get('pinInfoMap') or {}
        if isinstance(pins, dict):
            pins = list(pins.values())
        for p in pins:
            key = (des, str(p.get('pin') or p.get('number')))
            out[key] = p.get('net') or ''
    return out

new_comps = list(new['components'].values())
a, b = flatten(old), flatten(new_comps)
print('old pins', len(a), 'new pins', len(b))
only_old = {k: v for k, v in a.items() if k not in b}
only_new = {k: v for k, v in b.items() if k not in a}
diff = {k: (a[k], b[k]) for k in a if k in b and a[k] != b[k]}
print('only old', len(only_old), list(only_old.items())[:10])
print('only new', len(only_new), list(only_new.items())[:10])
print('net mismatch', len(diff), list(diff.items())[:30])
miss = {k: v for k, v in diff.items() if v[1] == '' and v[0]}
print('lost nets', len(miss), list(miss.items())[:30])
extra = {k: v for k, v in diff.items() if v[0] == '' and v[1]}
print('added nets', len(extra), list(extra.items())[:30])
print('old net names', len(set(a.values())), 'new net names', len(set(b.values())))
