"""Compare local pad geometry in one JLCEDA Pro PCB with a reviewed millimetre drawing profile."""
import argparse
from collections import defaultdict
from itertools import permutations
import json
import math
from pathlib import Path
import sys
from contest_pins import attrs, load, native, records, require, sha

PROFILE = Path(__file__).resolve().parents[1]/"profiles/pulse-land-patterns.json"
# Resolution for CAD comparison only. Never infer a manufacturing tolerance from this.
EPS = .001
MM = .0254


def dimensions(pad):
    copper = pad["defaultPad"]
    require((not pad.get("specialPad") and copper["padType"] in {"RECT","OVAL","ELLIPSE"}
             and not copper.get("radius") and pad["padAngle"] % 90 == 0 and
             max(abs(pad["padOffsetX"]),abs(pad["padOffsetY"]))*MM < EPS/2),
            "Unsupported local pad shape, offset or angle")
    def axes(shape, angle):
        require(angle % 90 == 0, "Unsupported angle")
        w, h = shape["width"]*MM, shape["height"]*MM
        require(min(w,h)>0 and all(map(math.isfinite,(w,h))), "Invalid dimensions")
        return (h,w) if angle%180 else (w,h)
    w,h = axes(copper,pad["padAngle"])
    shape = copper["padType"]
    row = dict(x=pad["centerX"]*MM,y=pad["centerY"]*MM,w=w,h=h)
    if pad["hole"]:
        require(pad["plated"] and pad["hole"]["holeType"] in {"SLOT","ROUND"} and pad["layerId"]==12,
                "Unsupported drilled pad")
        shape += "_"+pad["hole"]["holeType"]
        row["drill_w"],row["drill_h"]=axes(pad["hole"],pad["padAngle"]+pad["relativeAngle"])
    else:
        require(pad["layerId"]==1, "Unsupported SMD pad layer")
    return shape,row


def compare(fp, model):
    """Match duplicate numbers (shell tabs) by geometry without relying on library order."""
    groups, expected = defaultdict(list),defaultdict(list)
    for pad in records(fp,"PAD").values():
        groups[str(pad["num"])].append(dimensions(pad))
    for pin,shape,*values in model["pads"]:
        keys = ["x","y","w","h"] + (["drill_w","drill_h"] if "_" in shape else [])
        require(len(values)==len(keys) and all(math.isfinite(x) for x in values) and min(values[2:])>0,
                f"Invalid pad template {pin}")
        expected[str(pin)].append((shape,dict(zip(keys,values))))
    require(groups and groups.keys()==expected.keys(), "Missing or unexpected pad numbers")
    rows=[]
    for pin,targets in expected.items():
        group=groups[pin]
        require(len(group)==len(targets)<=6, f"Pad count or ambiguous duplicate group {pin}")
        def cost(order):
            return sum(math.hypot(a["x"]-b["x"],a["y"]-b["y"]) for (_,a),(_,b) in zip(order,targets))
        for (shape,actual),(kind,target) in zip(min(permutations(group),key=cost),targets):
            require(shape==kind and actual.keys()==target.keys(),f"Pad type {pin}")
            require(all(map(math.isfinite,actual.values())), "Non-finite pad coordinates")
            delta={k:round(actual[k]-v,6) for k,v in target.items() if abs(actual[k]-v)>EPS}
            rows.append(dict(pin=pin,shape=kind,actual={k:round(v,6) for k,v in actual.items()},
                             target=target,delta=delta))
    return rows


def inspect(pcb, profile=PROFILE, required=()):
    spec=load(profile)
    require(spec["unit"]=="mm" and spec["parts"], "Expected nonempty mm drawing profile")
    _,board,footprints=native(pcb,"PCB","FOOTPRINT")
    _,_,devices=native(pcb,"PCB","DEVICE")
    refs,ids,fps=attrs(board,"Designator"),attrs(board,"Device"),attrs(board,"Footprint")
    require(len(refs)==len(records(board,"COMPONENT"))==len(set(refs.values())), "Missing or duplicate reference")
    checked,uncovered,blocked={},{},{}
    for i,ref in refs.items():
        try:
            a=devices[ids[i]]["META","META"]["attributes"]
            candidates={v for v in (a.get("Supplier Part"),a.get("LCSC Purchase Code")) if v}
            require(len(candidates)==1, "Missing or conflicting purchase codes")
            code,=candidates
            if code not in spec["parts"]:
                uncovered[ref]=code
                continue
            model=spec["parts"][code]
            require(model["part"]==a["Manufacturer Part"] and model["page"] and model["url"] and
                    len(model["sha256"])==64 and model["datum"], "Drawing identity or source missing")
            require(a["Footprint"]==fps[i], "Footprint override requires review")
            for key in ("Supplier Part","LCSC Purchase Code","Manufacturer Part"):
                for value in (attrs(board,key).get(i),board["COMPONENT",i]["attrs"].get(key)):
                    require(not value or value==a.get(key), f"Instance override {key}")
            rows=compare(footprints[fps[i]],model)
            checked[ref]=dict(code=code,part=model["part"],footprint=fps[i],pads=rows,
                              differences=sum(bool(r["delta"]) for r in rows))
        except (ValueError,TypeError,KeyError,AttributeError) as e:
            blocked[ref]=str(e)
    for r in set(required)-checked.keys():
        blocked.setdefault(r,"Required component is absent or not covered")
    differences=sum(r["differences"] for r in checked.values())
    return dict(pcb_sha256=sha(pcb),profile_sha256=sha(profile),unit="mm",cad_resolution=EPS,
                status="blocked" if blocked or not checked else "different" if differences else "matched",
                checked=checked,uncovered=uncovered,blocked=blocked,
                pads=sum(len(r["pads"]) for r in checked.values()),differences=differences,
                production_release=False)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("pcb",type=Path)
    p.add_argument("--profile",default=PROFILE,type=Path)
    p.add_argument("--require",nargs="+",default=[],metavar="REF")
    p.add_argument("--all",action="store_true",help="Block on any unprofiled part")
    p.add_argument("--out",type=Path,help="New JSON report")
    args=p.parse_args()
    try:
        result=inspect(args.pcb,args.profile,args.require)
        if args.all and result["uncovered"]:
            result["status"]="blocked"
            print("Missing drawing profiles:",", ".join(sorted(result["uncovered"])))
        print(result["status"],"| parts",len(result["checked"]),"| pads",result["pads"],
              "| differing pads",result["differences"],"| unprofiled",len(result["uncovered"]))
        for ref,row in result["checked"].items():
            print(ref,row["code"],row["differences"],"/",len(row["pads"]),"differ")
        for ref,error in result["blocked"].items():
            print(ref,error)
        if args.out:
            with args.out.open("x",encoding="utf-8") as file:
                json.dump(result,file,ensure_ascii=False,indent=2)
                file.write("\n")
        sys.exit({"matched":0,"different":2,"blocked":1}[result["status"]])
    except (ValueError,KeyError,TypeError,OSError,AttributeError) as exc:
        sys.exit(f"Review blocked: {exc}")
