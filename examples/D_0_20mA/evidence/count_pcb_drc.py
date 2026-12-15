import json, os, sys, collections
BASE = os.path.dirname(os.path.abspath(__file__))
fn = sys.argv[1] if len(sys.argv) > 1 else 'pcb_check1.json'
txt = open(os.path.join(BASE, fn), encoding='utf-8', errors='replace').read()
d = json.loads([l for l in txt.splitlines() if l.startswith('{"ok"')][-1])
v = d['value']['drc']

def walk(node, out):
    if isinstance(node, dict):
        if 'errorType' in node:
            out.append(node)
        for x in node.values(): walk(x, out)
    elif isinstance(node, list):
        for x in node: walk(x, out)

errs = []
walk(v, errs)
print('total errors', len(errs))
print(collections.Counter((e.get('errorType'), e.get('errorObjType')) for e in errs).most_common(20))
for e in errs[:5]:
    print(json.dumps({k: e.get(k) for k in ('errorType','errorObjType','net','isFree','obj1Suffix','obj2Suffix')}, ensure_ascii=False))
nets = sorted(set(e.get('net') for e in errs if e.get('errorType') == 'No Connection' and e.get('net')))
print('open nets', len(nets), nets)
open(os.path.join(BASE, 'open_nets.json'), 'w', encoding='utf-8').write(json.dumps(nets, ensure_ascii=False))
