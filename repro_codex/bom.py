from checks import *
import os
from pathlib import Path
import openpyxl
b=live(Board('E'))
d=os.environ.get('E_INPUT_DIR')
p=next(Path(d).glob('*.xlsx'),None) if d else None
if p is None: raise SystemExit('Set E_INPUT_DIR to the local exam input folder (not shipped in the public repo)')
sh=openpyxl.load_workbook(p,read_only=True,data_only=True).active
codes=attr(b.s,'Supplier Part');fp=attr(b.p,'Footprint');rows=[]
for j,(_,name,refs,num,package,value,code) in enumerate(list(sh.values)[2:29],3):
 assert len(refs.split(','))==num
 for r in refs.split(','):
  if r.startswith('SCREW'):continue
  i=b.srefs[r]
  actual=attr(b.s,'Value').get(i) or attr(b.s,'Manufacturer Part').get(i)
  rows.append(dict(row=j,ref=r,expected_code=code,actual_code=codes.get(i),expected_value=value,actual_value=actual,expected_title=package,actual_title=b.lib[fp[b.refs[r]]]['META','META']['title']))
report=dict(source=p.name,sha256=sha(p),sheet=sh.title,part_count=len(rows),screws=len(records(b.p,'PAD')),code_mismatch=[v['ref']for v in rows if v['expected_code']!=v['actual_code']],literal_package_differences=[v['ref']for v in rows if v['expected_title']!=v['actual_title']],parts=rows)
assert set(v['ref']for v in rows)==set(b.refs)
write(b.ev/'bom.json',report)
print(report['part_count'],report['screws'],report['code_mismatch'])
print([(v['ref'],v['expected_value'],v['actual_value'])for v in rows if v['expected_value']!=v['actual_value']])
