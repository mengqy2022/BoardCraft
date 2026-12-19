"""Read-only transfer checks for single-page two-layer snapshots with default Track rules."""
import argparse
from collections import Counter, deque
from itertools import combinations
import json
from pathlib import Path
import hashlib
import re
import sys

from shapely import LineString, Point
from shapely.affinity import translate

from contest_audit import INPUT_ERRORS, ROOT, review
from contest_pins import (attrs, load, native, native_names, pad_nets, records, require, semantics)
from live_transfer import CASES, LOG, validate
from pulse_geometry import MM, physical_pads, add_ground_pours, copper_graph, require_pad_gap
import width_trial

OUTPUT = ROOT/"review/transfer-data.js"
# Contest engineering profile (references/power-ground.md), not a fabrication limit.
POWER_MIN = 10
POWER_DEFAULT = 20


def default_track(board, rules, rails):
    tracks = rules["cfg"]["config"]["Physics"]["Track"]
    keys = [k for k, row in tracks.items() if row["isSetDefault"]]
    require(len(keys) == 1, "Ambiguous Track default")
    name = keys[0]
    cfg = tracks[name]
    assigned = {n["name"]: n.get("Track") for n in rules["nets"] if n["type"] == "net"}
    require(all(assigned.get(n) == "default" for n in rails) and not rules["classes"]
            and not records(board, "RULE_SELECTOR") and
            not any(n.get("netType") for n in records(board,"NET").values()),
            "Custom Track assignment requires separate review")
    native_defaults = [v for i,v in records(board,"RULE").items()
                       if json.loads(i)==["RULE","TRACK",name] and v["ruleState"]=="DEFAULT"]
    require(len(native_defaults)==1, "No matching native default")
    ctx = native_defaults[0]["ruleContext"]
    require(ctx["unit"] == cfg["unit"] and ctx["unit"] in {"mm","mil"} and
            ctx["track"]["isOpen"] and cfg["form"]["status"]==1, "Unsupported Track mode")
    scale = MM if ctx["unit"]=="mm" else 1
    rows = ctx["track"]["content"]
    data = cfg["form"]["data"]
    require(len(rows)==len(data)==1 and rows[0]["layerId"]==1, "Unsupported per-layer rules")
    limits = [rows[0][key] for key in ("stroMin","stroDef","stroMax")]
    exported = [data["1"][k]/scale for k in ("minValue","defaultValue","maxValue")]
    require(0<limits[0]<=limits[1]<=limits[2] and
            all(abs(a-b)<1e-5 for a,b in zip(limits,exported)), "Track unit or limit mismatch")
    return dict(name=name, top_mil=limits, unit=ctx["unit"])


def width_state(width, minimum, maximum):
    if not minimum <= width <= maximum:
        return "TRACK_RANGE"
    if width < POWER_MIN:
        return "POWER_MIN"
    if width not in (POWER_MIN, POWER_DEFAULT):
        return "REVIEW"
    return "LOCAL" if width==POWER_MIN else "DEFAULT"


def widths(board, rails, cfg, ledger):
    lines = {i:v for i,v in records(board,"LINE").items() if v["layerId"] in (1,2)
             and v["netName"] in rails}
    require(all(not v.get("ruleName") for v in lines.values()), "Track override")
    low,_,high = cfg["top_mil"]
    result = []
    for rail in sorted(rails):
        subset = [v for v in lines.values() if v["netName"]==rail]
        result.append(dict(net=rail, widths=dict(sorted(Counter(t["width"] for t in subset).items())),
                           bottom=sum(t["layerId"]==2 for t in subset),
                           violations=[i for i,t in lines.items() if t["netName"]==rail and
                                       (t["width"]<POWER_MIN or
                                        (t["layerId"]==1 and not low<=t["width"]<=high))],
                           other=[i for i,t in lines.items() if t["netName"]==rail and
                                  t["width"] not in (POWER_MIN,POWER_DEFAULT)]))
    segments = []
    if ledger is not None:
        require(ledger["units"]=="mil","Unknown segment units")
        used = set()
        for row in ledger["segments"]:
            ids = row["tracks"]
            require(ids and len(ids)==len(set(ids)) and not used.intersection(ids)
                    and all(lines[k]["netName"]==row["net"] and lines[k]["layerId"]==row["layer"]
                            for k in ids), "Segment identity mismatch")
            used.update(ids)
            actual = {lines[i]["width"] for i in ids}
            require(len(actual)==1 and list(actual)==row["final_mil"], "Mixed or stale segment width")
            segments.append(dict(net=row["net"], tracks=ids, width=next(iter(actual)),
                                 clearance20=row["min_clearance_at_20mil"]))
        require(used==lines.keys(), "Incomplete power segment ledger")
    return dict(rails=result, segments=segments, count=len(lines))


def copper(board, pads, ground):
    objects = dict(pads)
    for i,t in records(board,"LINE").items():
        if t["layerId"] not in (1,2):
            continue
        geom = LineString([(t[p+"X"],t[p+"Y"]) for p in ("start","end")])
        objects["line:"+i]=(t["netName"],t["layerId"],geom.buffer(t["width"]/2))
    for i,t in records(board,"VIA").items():
        g=Point(t["centerX"],t["centerY"]).buffer(t["viaDiameter"]/2)
        objects["via:"+i]=(t["netName"],12,g)
    add_ground_pours(board,objects,ground)
    return copper_graph(objects)


def branch(graph, start, targets):
    """Traverse contiguous copper traces only. No shortcuts through other pins, vias or pours."""
    queue = deque([[start]])
    seen = {start}
    paths = {}
    while queue:
        path = queue.popleft()
        for k in sorted(graph.get(path[-1],set())-seen):
            seen.add(k)
            if k in targets:
                paths[k] = path+[k]
            elif k.startswith("line:"):
                queue.append(path+[k])
    return paths


def return_paths(graph,start):
    vias = {k for k in graph if k.startswith("via:")}
    return [(v, plane, chain) for v,chain in branch(graph,start,vias).items()
            for plane in sorted(graph[v]) if plane.startswith("fill:2.")]


def paired(graph,left,right):
    return [(a,b) for a in return_paths(graph,left) for b in return_paths(graph,right)
            if a[1]==b[1] and a[0]!=b[0]]


def cap_pool(inv, pads, values, positive, ground):
    caps, excluded = [], []
    for part in inv["components"]:
        if part["role"]!="电容":
            continue
        ref=part["ref"]
        terms = [k for k in pads if k.split(".")[0]==ref]
        plus = [k for k in terms if pads[k][0] in positive]
        minus = [k for k in terms if pads[k][0]==ground]
        if len(terms)==2 and len(plus)==len(minus)==1 and values.get(ref) in {"100nF","0.1uF"}:
            caps.append((plus[0],minus[0]))
        else:
            excluded.append(dict(ref=ref,value=values.get(ref),nets=[pads[k][0] for k in sorted(terms)]))
    return sorted(caps),excluded


def loops(inv,names,pads,graph,values,positive,ground):
    caps,excluded = cap_pool(inv,pads,values,positive,ground)
    rows=[]
    for pin,name in sorted(names.items()):
        if not re.fullmatch(r"VDD(?:_?\d+|A)?|VBAT|VCC",name.upper()):
            continue
        ref=pin.split(".")[0]
        paired_name = "VSS"+name.upper()[3:] if name.upper().startswith("VDD") else (
            "GND" if name.upper()=="VCC" else None)
        returns = [k for k,n in names.items() if k.split(".")[0]==ref and
                   n.upper()==paired_name and pads[k][0]==ground]
        net,layer,g = pads[pin]
        options=sorted((g.centroid.distance(pads[p][2].centroid),p,m)
                       for p,m in caps if net in positive and pads[p][:2]==(net,layer))
        row=dict(pin=pin,name=name,net=net,ground=returns[0] if len(returns)==1 else None,
                 candidate=None, distance=None, supply=[], pairs=[], issues=[])
        if not options:
            row["issues"].append("NO_CANDIDATE")
        else:
            distance,p,m = options[0]
            row.update(candidate=p,cap_ground=m,distance=round(distance*MM,4),
                       supply=branch(graph,pin,{p}).get(p,[]))
            if len(options)>1 and abs(options[1][0]-distance)<1e-6:
                row["issues"].append("TIED_CANDIDATES")
            if not row["supply"]:
                row["issues"].append("NO_DIRECT_TRACE")
            if not row["ground"]:
                row["issues"].append("UNMAPPED_RETURN")
            else:
                row["pairs"]=paired(graph,m,row["ground"])
                if not row["pairs"]:
                    row["issues"].append("NO_LOCAL_PAIR")
        rows.append(row)
    usage=Counter(r["candidate"] for r in rows if r["candidate"])
    for row in rows:
        if usage[row["candidate"]]>1:
            row["issues"].append("SHARED_CANDIDATE")
    return dict(candidates=caps,excluded=excluded,rows=rows)


def same_net(pads):
    pairs=[]
    for (a,(n,l,g)),(b,(m,r,h)) in combinations(sorted(pads.items()),2):
        if not n or n!=m or (l!=r and 12 not in (l,r)):
            continue
        pairs.append((g.distance(h),a,b))
    pairs.sort()
    return dict(count=len(pairs), nearest=list(pairs[0][1:]) if pairs else [],
                minimum_mm=round(pairs[0][0]*MM,5) if pairs else None,
                contact=[[a,b] for d,a,b in pairs if d<=1e-9])


def check(folder):
    ev=folder/"evidence"
    inv=load(ev/"inventory.json")
    project=inv["project"]
    policy=load(ROOT/"profiles/contest-examples.json").get(project,{})
    baseline=review(folder,policy,False)
    checks=baseline["checks"]
    for key in ("routing","pin_parity","reopened","rule_gate"):
        require(checks[key]["status"]=="ok",f"Missing or stale {key}")
    require(inv["layers"]==2,"Requires two layers")
    base=folder/project
    pcb=next(base.rglob("*.epcb2"))
    _,board,fps=native(pcb,"PCB","FOOTPRINT")
    _,page,lib=native(next(base.rglob("*.esch2")),"SCH_PAGE")
    names=native_names(page,lib,attrs(board,"Designator").values(),board)
    pads=physical_pads(board,fps)
    nets=pad_nets(board)
    require(set(nets)==set(names) and set(pads)==set(nets),"Unsupported composite or missing pad")
    positive={v["name"] for v in inv["nets"] if v["class"]=="power"}
    grounds=[v["name"] for v in inv["nets"] if v["class"]=="ground"]
    require(positive and len(grounds)==1,"Need classified supplies and one ground")
    ground=grounds[0]
    rails=positive|{ground}
    rules=load(ev/"native-rules.json")
    cfg=default_track(board,rules,rails)
    ledger=ev/"width.json"
    tracks=widths(board,rails,cfg,load(ledger) if ledger.is_file() else None)
    graph=copper(board,pads,ground)
    devices=native(pcb,"PCB","DEVICE")[2]
    values={r:devices[attrs(board,"Device")[i]]["META","META"]["attributes"].get("Value")
            for i,r in attrs(board,"Designator").items()}
    paths=loops(inv,names,pads,graph,values,positive,ground)
    paths["unmapped"] = sorted(pin for pin,net in nets.items() if net in positive
                               and pin.split(".")[0] in {v["ref"] for v in inv["components"] if v["role"]=="芯片或模块"}
                               and not any(r["pin"]==pin for r in paths["rows"]))
    same=same_net(pads)
    return dict(project=project, revision=inv["source_sha256"], pins=len(nets),
                connected=len([s for s in nets.values() if s]), parts=len(values),
                networks=len(inv["nets"]),stage={k:checks[k]["status"] for k in ("layout","final")},
                roles=checks["pin_roles"],same=same,track=cfg,width=tracks,loops=paths,
                production_release=False), (inv,board,pads,graph,names,nets,policy)


def benchmark(result,inputs):
    inv,board,pads,graph,names,nets,policy=inputs
    rows=[]
    def sample(kind,label,expected,observed):
        rows.append(dict(kind=kind,label=label,expected=expected,observed=observed))
    # Net classes alone do not prove positive polarity. Use only positively identified
    # rails and a known ground symbol or an explicit pin in the project policy.
    gnd=next(n["name"] for n in inv["nets"] if n["class"]=="ground")
    power=next(n["name"] for n in inv["nets"] if n["class"]=="power")
    domain={**policy,"basis":policy.get("basis","A/B single positive supply domains"),
            "positive_rails":[power]}
    candidates=sorted(k for k,v in nets.items() if v==gnd and
                      (policy.get("expected_pins",{}).get(k)==gnd or names[k].startswith("VSS")))
    require(candidates,"No explicit ground pin fixture")
    pin=candidates[0]
    for v in (gnd,power,gnd):
        errors=semantics(names,{**nets,pin:v},inv,domain)["errors"]
        sample("pin",pin+" → "+v,v!=gnd,any(e.split()[1]==pin for e in errors))
    a,b=result["same"]["nearest"]
    g,h=pads[a][2],pads[b][2]
    for label,t,expected in [("原位",h,False),("重叠",translate(h,g.centroid.x-h.centroid.x,
                              g.centroid.y-h.centroid.y),True),("恢复",h,False)]:
        try:
            require_pad_gap(a,g,b,t)
            detected=False
        except ValueError as err:
            require(str(err)==f"Overlapping pads {a} / {b}", "Unrelated pad failure")
            detected=True
        sample("pads",label,expected,detected)
    for row in result["loops"]["rows"]:
        if not row["ground"] or not row["pairs"]:
            continue
        cap,ref=row["cap_ground"],row["ground"]
        without={v[0] for v in return_paths(graph,cap)}
        for label,removed in [("原位",set()),("移除局部地孔",without),("恢复",set())]:
            trial={k:neighbors-removed for k,neighbors in graph.items() if k not in removed}
            sample("via",cap+" / "+ref+" "+label,bool(removed),not paired(trial,cap,ref))
    return rows


def rail_scene(inputs,rail):
    _,board,pads,_,_,_,_=inputs
    traces={k:[v[s] for s in ("startX","startY","endX","endY")] for k,v in
            records(board,"LINE").items() if v["netName"]==rail and v["layerId"]==1}
    outlines={pin:[[round(x,4),round(y,4)] for x,y in g.exterior.coords]
              for pin,(net,l,g) in pads.items() if net==rail}
    return dict(traces=traces,pads=outlines)


def drc_objects(trial, track):
    """Require exact CLI coverage and attribution, including every modified ID."""
    width=trial["width"]
    low,_,high=track["top_mil"]
    expected=sorted(trial["actual"]) if not low<=width<=high else []
    if not expected:
        require(trial["drc"]==[], "Unexpected DRC result")
        return []
    groups=trial["drc"]
    require(len(groups)==1 and groups[0]["name"]=="Physical Error" and
            groups[0]["count"]==len(expected) and len(groups[0]["list"])==1, "DRC group mismatch")
    section=groups[0]["list"][0]
    require(section["name"]=="Track" and section["count"]==len(expected), "DRC count mismatch")
    objects=[]
    for fault in section["list"]:
        param=fault["explanation"]["param"]
        data=fault["explanation"]["errData"]
        require(fault["errorObjType"]=="Track" and fault["ruleName"]==data["name"]==track["name"]
                and param["type"]=="TrackError" and param["width"]==f"{width}mil"
                and data["layerIds"]==[1] and fault["objs"]==[data["obj1"]], "Unexpected DRC reason")
        objects.append(data["obj1"])
    require(sorted(objects)==expected,"Wrong DRC objects")
    return objects


def build():
    fresh=load(LOG)
    trials=load(width_trial.LOG)
    cases={}
    for key,folder in CASES.items():
        result,inputs=check(folder)
        result["live"]=validate(folder,fresh[key])
        rail,steps=width_trial.validate(folder,trials[key])
        result["rail"]=rail
        result["scene"]=rail_scene(inputs,rail)
        low,_,high=result["track"]["top_mil"]
        rows=benchmark(result,inputs)
        result["steps"]=[]
        for trial in steps:
            width=trial["width"]
            observed=drc_objects(trial,result["track"])
            state=width_state(width,low,high)
            result["steps"].append(dict(width=width,count=len(trial["actual"]),errors=len(observed),state=state,
                                        rat=trial["rat"]["total"],objects=observed))
            rows.append(dict(kind="width",label=f"{rail} {width} mil",expected=width==8,
                             observed=state in ("TRACK_RANGE","POWER_MIN")))
        result["samples"]=rows
        result["metrics"]={tag:sum(s["expected"]==expected and s["observed"]==observed for s in rows)
                           for tag,expected,observed in (("tp",True,True),("fp",False,True),
                                                       ("fn",True,False),("tn",False,False))}
        require(not result["metrics"]["fn"] and not result["metrics"]["fp"], "Fixture regression")
        cases[key]=result
    sources = [LOG,width_trial.LOG,ROOT/"profiles/contest-examples.json",ROOT/"references/power-ground.md"]
    for folder in CASES.values():
        sources += [folder/"evidence"/name for name in ("inventory.json","native-rules.json","width.json")
                    if (folder/"evidence"/name).is_file()]
    return dict(cases=cases,production_release=False,profile=dict(minimum=POWER_MIN,default=POWER_DEFAULT),
                inputs_lf={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                           for p in sources})


def payload(report):
    return "window.TRANSFER = "+json.dumps(report,sort_keys=True,ensure_ascii=False,
                                           separators=(",",":")).replace("<",r"\u003c")+";\n"


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument("--write",action="store_true",help="Rebuild review/transfer-data.js")
    modes.add_argument("--check",action="store_true",help="Verify the two recorded trials (default)")
    modes.add_argument("--folder",type=Path,help="Inspect a compatible snapshot without injecting faults")
    args=parser.parse_args()
    try:
        if args.folder:
            print(json.dumps(check(args.folder)[0],ensure_ascii=False,indent=2))
        else:
            report=build()
            content=payload(report)
            if args.write:
                OUTPUT.write_text(content,encoding="utf8",newline="\n")
            require(OUTPUT.read_text(encoding="utf8")==content,"Stale transfer data")
            for key,c in report["cases"].items():
                print(key,c["project"],c["metrics"],"CLI errors",[s["errors"] for s in c["steps"]])
            print("Saved trial evidence verified. Production HOLD. No new EDA session.")
    except INPUT_ERRORS as exc:
        sys.exit(f"Blocked: {exc}")
