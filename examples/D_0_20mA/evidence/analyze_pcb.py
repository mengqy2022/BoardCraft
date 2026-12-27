import json, collections, os
BASE = os.path.dirname(os.path.abspath(__file__))
import sys, os
sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../tools')))
from d_readonly_source import require
d = json.load(open(str(require('raw_pcb.json')), encoding='utf-8'))
print('top', type(d).__name__, list(d.keys()) if isinstance(d, dict) else len(d))
if isinstance(d, dict) and 'value' in d:
    v = d['value']
    print('value keys', list(v.keys()) if isinstance(v, dict) else type(v).__name__)
    if isinstance(v, dict):
        for k, val in v.items():
            print(' ', k, type(val).__name__, len(val) if hasattr(val, '__len__') else '')
        for k in ('comps', 'lines', 'vias', 'pours', 'poured', 'polys'):
            arr = v.get(k)
            if isinstance(arr, list) and arr:
                print('\n', k, 'sample', json.dumps(arr[0], ensure_ascii=False)[:1600])
