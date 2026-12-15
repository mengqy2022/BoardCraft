import json, collections, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
fn = sys.argv[1] if len(sys.argv) > 1 else 'redraw_pcb_final.json'
d = json.load(open(os.path.join(BASE, fn), encoding='utf-8'))
v = d.get('value', d)
print('keys', list(v.keys()) if isinstance(v, dict) else type(v).__name__)
for k in ('drc', 'checks', 'result'):
    arr = v.get(k) if isinstance(v, dict) else None
    if isinstance(arr, list):
        print(k, 'n=', len(arr))
        print(collections.Counter((x.get('type'), x.get('rule')) for x in arr if isinstance(x, dict)).most_common(20))
        for x in arr[:3]: print(json.dumps(x, ensure_ascii=False)[:1200])
