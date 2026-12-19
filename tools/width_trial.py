"""Change one entire supply rail only on a disposable headless CLI copy."""
import argparse
import json
from pathlib import Path

from contest_audit import ROOT
from contest_pins import load, native, records, require
from live_transfer import CASES, inspect
from live_pulse import PCB, PINS

LOG = ROOT/"evidence/transfer-width.json"
SCRIPT = PINS + """
const read = async()=>Object.fromEntries((await eda.pcb_PrimitiveLine.getAll()).map(t=>
  [t.getState_PrimitiveId(),[t.getState_Net(), t.getState_Layer(), t.getState_LineWidth()]]));
const ref=await read(), changes=Object.entries(ref).filter(([id,[n]])=>n===rail);
if (!changes.length || changes.some(([id,[n,l,w]])=>l!==1||w!==20)) throw Error("Bad initial rail");
const rows=[];
for (const width of [20,10,8,20]) {
  if(rows.length)for(const [id] of changes)await eda.pcb_PrimitiveLine.modify(id,{lineWidth:width});
  const result=await (async()=>{""" + PCB + """})();
  const now=await read();
  if(Object.keys(now).length!==Object.keys(ref).length ||
    Object.entries(ref).some(([id,[n,l,w]])=>!now[id]||now[id][0]!==n||now[id][1]!==l||
      now[id][2]!== (n===rail?width:w))) throw Error("Unexpected track edit");
  if(JSON.stringify(result.pins)!==JSON.stringify(rows[0]?.pins??result.pins))
      throw Error("Netlist changed");
  rows.push({...result,width,actual:Object.fromEntries(changes.map(([id])=>[id,now[id][2]]))});
}
return rows
"""


def target(folder):
    inv=load(folder/"evidence/inventory.json")
    board=native(folder/inv["project"]/"pcb/PCB1.epcb2","PCB")[1]
    lines=records(board,"LINE")
    options=[]
    for net in inv["nets"]:
        if net["class"]!="power":
            continue
        tracks={k:v for k,v in lines.items() if v["netName"]==net["name"]}
        if tracks and all(v["layerId"]==1 and v["width"]==20 for v in tracks.values()):
            options.append((net["name"],sorted(tracks)))
    require(len(options)==1,"Ambiguous uniform rail")
    return options[0]


def validate(folder, report):
    rail, ids=target(folder)
    from live_transfer import validate as baseline
    rows=report["pcb"]
    require(report["rail"]==rail and [r["width"] for r in rows]==[20,10,8,20],"Wrong trial sequence")
    for row in (rows[0],rows[-1]):
        baseline(folder,{**report,"pcb":row})
    for row in rows:
        require(row["actual"]==dict.fromkeys(ids,row["width"]), "Unexpected width or partial trial")
        require(row["pins"]==rows[0]["pins"] and row["lines"]==rows[0]["lines"]
                and row["via"]==rows[0]["via"] and isinstance(row["drc"],list)
                and row["rat"]==rows[0]["rat"],"Trial changed connectivity")
    return rail,rows


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    require(not args.out.exists(),"Use a new evidence file")
    data={}
    for key, folder in CASES.items():
        rail,_=target(folder)
        script="const rail="+json.dumps(rail)+";"+SCRIPT
        result=inspect(folder,lambda invoke:invoke(script))
        result["rail"]=rail
        validate(folder,result)
        data[key]=result
        print(key,rail,[(r["width"],len(r["drc"]),str(r["drc"])[:130]) for r in result["pcb"]],flush=True)
    with args.out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
        f.write("\n")
