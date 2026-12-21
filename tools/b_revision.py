"""Check B R2 against the archived B, the ABLS drawing and live CLI evidence."""
import argparse
from collections import Counter
import csv
import json

from shapely import LineString, Point, Polygon, box, union_all
from contest_audit import ROOT, review
from contest_pins import attrs, load, native, pad_nets, records, require, sha
from land_patterns import inspect
from live_pulse import hashes
from live_transfer import CASES
from pulse_geometry import MM, add_ground_pours, copper_graph, physical_pads
from route_rules import select
from transfer import branch, check, paired

FOLDER = ROOT/"examples/B_STM32_R2"
DRAWING = ROOT/"profiles/b-abls.json"
REPORT = FOLDER/"evidence/comparison.json"
# Project-specific roles. VBAT has no dedicated return pin. Inspect the local VSS_3.
LOOPS = {"U1.1": ("C10","U1.47","100nF"), "U1.24": ("C2","U1.23","100nF"),
         "U1.36": ("C3","U1.35","100nF"), "U1.48": ("C1","U1.47","100nF"),
         "U1.9": ("C4","U1.8","10nF"), "U3.16": ("C11","U3.1","100nF"),
         "U2.3": ("C8","U2.1","10uF"), "U2.4": ("C9","U2.1","10uF")}
FEEDS = {"C12": ("C1","U1.47","4.7uF"), "C13": ("C4","U1.8","1uF")}


def trace(t):
    return LineString([(t[k+"X"],t[k+"Y"]) for k in ("start","end")])


def clock(board):
    fills={}
    add_ground_pours(board,fills)
    top,bottom=[union_all([g for _,layer,g in fills.values() if layer==l]) for l in (1,2)]
    report={}
    for net in ("OSC_IN","OSC_OUT"):
        tracks=[t for t in records(board,"LINE").values() if t["netName"]==net]
        require(tracks and all(t["layerId"]==1 for t in tracks) and
                not any(v["netName"]==net for v in records(board,"VIA").values()),"Clock layer change")
        shapes=[trace(t) for t in tracks]
        report[net]=dict(total_mm=round(sum(g.length for g in shapes)*MM,4),
                         gap_mm=round(sum(g.difference(bottom).length for g in shapes)*MM,4),
                         uncovered_mm2=round(union_all([trace(t).buffer(t["width"]/2)
                             for t in tracks]).difference(bottom).area*MM**2,6))
    return report,top


def feed_reachable(board,pads,source,capacitor=None):
    """Remove the capacitor's land area from the 3V3 model, including trace overlaps.

    This detects geometric bypasses, not the electrical removal of a parallel capacitor.
    Keep disconnected fragments separate. No 3V3 plane or arc is supported here.
    """
    require(all(v["netName"]=="GND" for v in records(board,"POUR").values())
            and not records(board,"ARC"),"Unsupported power geometry")
    net,layer,cut=pads[capacitor or source]
    require(layer==1 and net=="3V3" and pads[source][0]==net,"Unexpected feed pad")
    pieces={k:v for k,v in pads.items() if v[0]==net and k!=capacitor}
    for k,t in records(board,"LINE").items():
        if t["netName"]!=net:
            continue
        geom=trace(t).buffer(t["width"]/2)
        if capacitor and t["layerId"]==layer:
            geom=geom.difference(cut.buffer(.001))
        for i,g in enumerate(getattr(geom,"geoms",[geom])):
            if not g.is_empty:
                pieces[k,i]=(net,t["layerId"],g)
    for k,t in records(board,"TEARDROP").items():
        if t["netName"]!=net:
            continue
        xy=[v for v in t["path"] if v!="L"]
        require(len(xy)%2==0 and all(isinstance(v,(int,float)) for v in xy),"Unsupported teardrop")
        geom=Polygon(zip(xy[::2],xy[1::2]))
        if capacitor and t["layerId"]==layer:
            geom=geom.difference(cut.buffer(.001))
        for i,g in enumerate(getattr(geom,"geoms",[geom])):
            if not g.is_empty:
                pieces["tear",k,i]=(net,t["layerId"],g)
    for k,v in records(board,"VIA").items():
        if v["netName"]==net:
            pieces[k]=(net,12,Point(v["centerX"],v["centerY"]).buffer(v["viaDiameter"]/2))
    graph=copper_graph(pieces)
    todo=[source]
    seen=set()
    while todo:
        item=todo.pop()
        if item not in seen:
            seen.add(item)
            todo.extend(graph.get(item,()))
    return seen


def feed_checks(board,pads):
    pairs={"C13":"U1.9","C4":"U1.9","C10":"U1.1","C11":"U3.16",
           "C1":"U1.48","C2":"U1.24","C3":"U1.36","C12":"U1.48"}
    reachable=feed_reachable(board,pads,"U2.4")
    require(set(pairs.values()) | {c+".1" for c in pairs} <= reachable, "Unpowered branch")
    return {c:pin not in feed_reachable(board,pads,"U2.4",c+".1") for c,pin in pairs.items()}


def placement(board):
    return {ref:[c["x"],c["y"],c["angle"],c["layerId"],c["locked"]]
            for k,ref in attrs(board,"Designator").items() for c in [board["COMPONENT",k]]}


def geometry(folder):
    baseline,(_,old,oldpads,_,_,oldnets,_)=check(CASES["B"])
    current,(inv,board,pads,graph,names,nets,_)=check(folder)
    ev=folder/"evidence"
    directory=folder/inv["project"]
    pcb=directory/"pcb/PCB1.epcb2"
    sch=directory/"sch/Main/P1.esch2"
    project=load(directory/(inv["project"]+".eprj3"))
    old_project=load(CASES["B"]/"BoardCraft_B_Codex/BoardCraft_B_Codex.eprj3")
    for kind in ("boards","schematics","sheets","pcbs"):
        require(not project["profile"][kind].keys() & old_project["profile"][kind].keys(),
                "Reused source document identity")
    op,cp=placement(old),placement(board)
    for ref in ("J1","J2","SW1","U1","U2","U3"):
        require(op[ref]==cp[ref],"Changed fixed placement "+ref)
    for kind in ("POLY","PAD","RULE","RULE_SELECTOR"):
        require(records(old,kind)==records(board,kind),"Mechanical or rule edit "+kind)
    added={c+"."+n:net for c in ("C10","C11","C12","C13") for n,net in [("1","3V3"),("2","GND")]}
    require(len(oldnets)==102 and nets=={**oldnets,**added},"Unexpected pin change")
    require(names["Y1.2"]=="2" and nets["Y1.2"]=="OSC_OUT" and nets["Y1.1"]=="OSC_IN",
            "Crystal terminal mismatch")
    require(not current["same"]["contact"] and not any(r["violations"] or r["other"]
            for r in current["width"]["rails"]),"Power width or pad contact")
    for stage in ("schematic","final"):
        require(load(ev/f"rules-{stage}.json")==select(inv,stage),"Stale rule assignment")
    require(hashes(directory)==load(ev/"reopened.json")["sources"],"Project sources changed")
    first=ev/"before-teardrops.epcb2"
    raw=native(first,"PCB")[1]
    initial=load(ev/"first_pass.json")
    require(initial["result"]==load(ev/"pcb.json") and initial["result"]["drc"]==[]
            and initial["result"]["rat"]["total"]==0, "Initial PCB check changed")
    require(sha(first)==initial["sha256"] and not records(raw,"TEARDROP")
            and records(board,"TEARDROP"),"Invalid first pass")
    for kind in ("LINE","PAD_NET","VIA","COMPONENT","POUR","RULE"):
        require(records(raw,kind)==records(board,kind),"Edit after initial DRC "+kind)
    saved=load(ev/"schematic.json")
    require(saved["pins"]==load(ev/"pcb.json")["pins"] and load(ev/"names.json")["pass"],
            "UID or label mismatch")
    require(all(v["type"]=="warn" for v in saved["drc"]) and
            Counter(v["rule"] for v in saved["drc"])=={"SHOWDANDLING":3,"ATTRMATCHCODE":1},
            "Review changed warnings")
    page=native(sch,"SCH_PAGE")[1]
    dangling=sorted(attrs(page,"NET")[p["primitiveId"]] for w in saved["drc"]
                    if w["rule"]=="SHOWDANDLING" for p in w["primitives"])
    require(dangling==["USBFS_DM","USB_DM","USB_DP"],"Review changed USB stubs")
    models=[inspect(p,DRAWING,["Y1"]) for p in (CASES["B"]/"BoardCraft_B_Codex/pcb/PCB1.epcb2",pcb)]
    require([m["status"] for m in models]==["different","matched"],"ABLS drawing mismatch")
    original_clock,_=clock(old)
    final_clock,top=clock(board)
    require(all(r["uncovered_mm2"]==0 for r in final_clock.values()),"Clock reference void")
    require(not top.intersects(union_all([pads[k][2] for k in ("Y1.1","Y1.2","C5.1","C6.1")]).envelope),
            "Top copper in crystal window")
    devs=native(pcb,"PCB","DEVICE")[2]
    parts={r:devs[attrs(board,"Device")[i]]["META","META"]["attributes"]
           for i,r in attrs(board,"Designator").items()}
    with (folder/"bom.csv").open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    require(len(rows)==len(parts) and {r["Ref"] for r in rows}==parts.keys(),"BOM coverage")
    for r in rows:
        a=parts[r["Ref"]]
        require((r["LCSC"],r["MPN"],r["Value"])==tuple(a.get(k) or "" for k in
                ("Supplier Part","Manufacturer Part","Value")),"Stale BOM "+r["Ref"])
    loops={}
    def link(start,cap,ret,value):
        end=cap+".1"
        route=branch(graph,start,{end}).get(end)
        returns=paired(graph,cap+".2",ret)
        require(parts[cap]["Value"]==value and route and returns and
                pads[start][1]==pads[end][1]==1,"Missing local path "+cap)
        loops[start]=dict(cap=cap,value=value,supply=route,ground=ret,returns=returns,
                          distance_mm=round(pads[start][2].centroid.distance(pads[end][2].centroid)*MM,4))
    for pin,args in LOOPS.items():
        link(pin,*args)
    for large,(small,ret,value) in FEEDS.items():
        link(small+".1",large,ret,value)
    trial=ev/"trial.epcb2"
    _,test,footprints=native(trial,"PCB","FOOTPRINT")
    sample=load(ev/"trial-pcb.json")
    snapshot=load(ev/"trial-reopened.json")
    require(snapshot["before"]==snapshot["after"] and snapshot["after"]["pcb"]==[]
            and snapshot["after"]["rat"]==0 and snapshot["after"]["board"]["VIA"]==sample["via"]
            and sha(trial)==snapshot["pcb_sha256"] and pad_nets(test)==nets
            and sample["pins"]==saved["pins"] and sample["drc"]==[] and sample["rat"]["total"]==0,
            "Invalid comparison trial")
    trial_cuts=feed_checks(test,physical_pads(test,footprints))
    require({c for c,ok in trial_cuts.items() if not ok}=={"C1","C2","C4","C12"},"Trial no longer matches")
    cuts=feed_checks(board,pads)
    require(all(cuts.values()),"Bypassed feed pad")
    clearances={}
    for ref in sorted(cp):
        gap,a,b=min((g.distance(h),a,b) for a,(_,_,g) in pads.items() if a.startswith(ref+".")
                    for b,(_,_,h) in pads.items() if not b.startswith(ref+"."))
        clearances[ref]=dict(closest=[a,b],pad_gap_mm=round(gap*MM,5))
    labels=[v for v in records(board,"ATTR").values() if v["key"]=="Designator" and v["valueVisible"]]
    require({r["value"] for r in labels}==parts.keys() and all(r["fontFamily"]=="Arial"
            for r in labels+list(records(board,"STRING").values())),"Review label coverage")
    strings=labels+list(records(board,"STRING").values())
    for r in strings:
        x,y,h=r["x"],r["y"],r["fontSize"]
        w=.32*h*len(r.get("value") or r["text"])
        area=box(x-w,y-h/2,x+w,y+h/2)
        require(not any(trace(t).buffer(t["width"]/2).intersects(area)
                        for t in records(board,"LINE").values() if t["layerId"]==1),"Silk trace projection")
    return dict(trial_cuts=trial_cuts,sources=hashes(directory),original=baseline["revision"],pins=len(nets),retained=len(oldnets),
                parts=len(parts),nets=len(inv["nets"]),width=current["width"]["rails"],
                gaps=clearances,old_same=baseline["same"],same=current["same"],paths=loops,
                footprint=[m["checked"]["Y1"] for m in models],drawing=sha(DRAWING),cuts=cuts,
                clock_before=original_clock,clock=final_clock,teardrops=len(records(board,"TEARDROP")),
                dangling=dangling,labels=len(labels),production_release=False)


def verify():
    report=geometry(FOLDER)
    require(json.loads(json.dumps(report))==load(REPORT),"Stale B R2 comparison")
    status=review(FOLDER,{},False)["checks"]["final"]
    require(status["status"]=="blocked" and status.get("issues")
            and all(i.endswith(": not passed") for i in status["issues"]),"Review B final-stage evidence")
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",help="Recompute archived evidence")
    parser.parse_args()
    data=verify()
    print("B R2 |",data["parts"],"parts |",data["retained"],"pins preserved |",len(data["paths"]),
          "local paths |",data["teardrops"],"teardrops | production HOLD")
