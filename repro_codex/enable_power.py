from native import *
b=Board('E')
doc=documents(b.pcb)
doc[-1][1]['ACTIVE_LAYER','ACTIVE_LAYER']['layerId']=1
b.pcb.write_bytes(data(doc).encode())
with Session(b) as se:
 se.activate(1)
 obj=se.call("""const p=eda.pcb_Drc;
 const nets=['+3V3','+5V','VBUS1','VBUS2','VBAT','A3V3','EXT_BAT'];
 const ok=await p.addNetToNetClass('PWR_Class',nets);
 await new Promise(r=>setTimeout(r,350));await eda.pcb_Document.save();
 return {ok,cfg:await p.getCurrentRuleConfiguration(),nets:await p.getNetRules(),classes:await p.getAllNetClasses()}""")
 print(obj.get('ok'),obj['classes'],flush=True)
 write(b.ev/'power-class-apply.json',obj)
