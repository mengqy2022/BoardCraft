"""Read an editable single-board JLCEDA Pro project. All project inputs stay read-only."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
import hashlib
import math
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from contest_pins import (attrs, connected, inventory_pins, load, native, native_names,
                          pad_nets, readback, records, require, sha)
from electrical_math import gain, rail_tree, supply_drop, thermal
from pulse_geometry import MM, physical_pads
from transfer import branch, copper, paired

ROOT=Path(__file__).resolve().parents[1]
LIB=ROOT/"profiles/electrical-parts.json"
CLI=ROOT/"evidence/electrical-suite-cli.json"
INDEX=ROOT/"evidence/electrical-suite.json"
HTML=ROOT/"review/electrical-suite.html"
TEMPLATE=ROOT/"tools/electrical-view.html"
GATE=ROOT/"evidence/electrical-suite-gate.json"
LIVE_METHOD="CLI copy / rebuildAllCopperRegions / check(true,false,true) / getRatlines"
IDENTITY=("Manufacturer Part","Manufacturer","Supplier Part","Supplier Footprint","Value",
          "Temperature Coefficient","Tolerance","Voltage Rating")


def snapshot(project):
    project=Path(project).resolve()
    if project.is_dir():
        files=list(project.glob("*.eprj3"))
        require(len(files)==1,"Select a single .eprj3 project")
        project=files[0]
    root=project.parent
    require(project.suffix==".eprj3" and project.is_file(),"Expected an editable .eprj3")
    profile=load(project)["profile"]
    require(all(len(profile[k])==1 for k in ("boards","pcbs","schematics","sheets")),
            "Review multi-board or multi-page design separately")
    pcbid,schid,sheetid=[next(iter(profile[k])) for k in ("pcbs","schematics","sheets")]
    board_id=next(iter(profile["boards"]))
    require(profile["pcbs"][pcbid]["board"]==profile["schematics"][schid]["board"]==board_id
            and profile["sheets"][sheetid]["schematic_uuid"]==schid,"Mixed project identity")
    def one(pattern):
        files=list(root.glob(pattern))
        require(len(files)==1 and files[0].resolve().is_relative_to(root),"Missing or ambiguous "+pattern)
        return files[0]
    pcb,sch,cfg=one("pcb/*.epcb2"),one("sch/*/*.esch2"),one("sch/*/*.ecfg")
    require(cfg.parent==sch.parent,"Wrong schematic configuration")
    files={p.relative_to(root).as_posix():sha(p) for p in (project,pcb,sch,cfg)}
    bid,b,fps=native(pcb,"PCB","FOOTPRINT")
    sid,page,symbols=native(sch,"SCH_PAGE")
    require((bid,sid)==(pcbid,sheetid),"Document identity mismatch")
    libs=[native(f,kind,"DEVICE")[2] for f,kind in ((pcb,"PCB"),(sch,"SCH_PAGE"))]
    refs=attrs(b,"Designator")
    srefs=attrs(page,"Designator")
    require(refs and len(refs)==len(records(b,"COMPONENT"))==len(set(refs.values()))
            and Counter(refs.values())==Counter(srefs.values()),"Ambiguous components or multi-unit symbols")
    byref={r:k for k,r in srefs.items()}
    uids,parts={},{}
    devices,sd=attrs(b,"Device"),attrs(page,"Device")
    suid=attrs(page,"Unique ID")
    overrides={key:attrs(page,key) for key in IDENTITY}
    for ident,ref in refs.items():
        key=byref[ref]
        uid=b["COMPONENT",ident]["attrs"]["Unique ID"]
        require(uid and uid==suid[key] and uid not in uids.values(),"Component UID mismatch "+ref)
        uids[ref]=uid
        did=devices[ident]
        require(did==sd[key],"Different device "+ref)
        attrs_b,attrs_s=[lib[did]["META","META"]["attributes"] for lib in libs]
        require(all((attrs_b.get(k) or "")==(attrs_s.get(k) or "") for k in IDENTITY),
                "Device library mismatch "+ref)
        part={k:attrs_b.get(k) or "" for k in IDENTITY}
        for attr,values in overrides.items():
            if values.get(key) and part[attr]:
                require(values[key]==part[attr],"Schematic override "+ref+" "+attr)
        parts[ref]=part
    nets=pad_nets(b)
    names=native_names(page,symbols,refs.values(),b)
    require(names.keys()==nets.keys(),"Pin to land mismatch")
    layers=sorted(x["layerId"] for x in records(b,"LAYER").values()
                  if x["use"] and x["layerType"] in ("TOP","BOTTOM","SIGNAL","PLANE"))
    return dict(project=project.stem,files=files,parts=parts,board=b,footprints=fps,
                uids=uids,nets=nets,names=names,layers=layers,root=root)


def verify_cli(s,record):
    require(record["sources"]==s["files"] and record["name"]==s["project"],"Stale CLI sources")
    sch=record.get("sch") or record["schematic"]
    pcb=record["pcb"]
    require(sch["pins"]==pcb["pins"] and readback(pcb)==s["nets"]
            and {r:x["uid"] for r,x in pcb["pins"].items()}==s["uids"],"CLI pin or UID mismatch")
    rat=pcb["rat"]
    require(record.get("method")==LIVE_METHOD and isinstance(pcb["drc"],list) and isinstance(sch["drc"],list)
            and rat["hasMore"] is False and type(rat["total"]) is int and rat["total"]==len(rat["items"])
            and pcb["via"]==len(records(s["board"],"VIA")) and record["tool"].startswith("JLCEDA Pro ")
            and datetime.fromisoformat(record["utc"]).tzinfo,"Incomplete CLI evidence")
    return dict(utc=record["utc"],tool=record["tool"],pcb=len(pcb["drc"]),rat=pcb["rat"]["total"],
                errors=sum(x.get("type")!="warn" for x in sch["drc"]),
                warnings=[x["rule"] for x in sch["drc"] if x.get("type")=="warn"])


def sample(s,plane=False):
    from ground_gerber import export_bottom
    from live_pulse import PCB
    def collect(invoke):
        return invoke(PCB),export_bottom(invoke)
    from live_pulse import files, inspect_copy, command
    with TemporaryDirectory(prefix="BoardCraft-screen-") as tmp:
        target=Path(tmp)/s["project"]
        require(set(s["files"])==set(files(target)), "Live mode requires sch/Main/P1 and pcb/PCB1")
        for filename,digest in s["files"].items():
            dest=target/filename
            dest.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(s["root"]/filename,dest)
            require(sha(dest)==digest,"Changed source while copying")
        raw=None
        if plane:
            sch,(pcb,raw)=inspect_copy(target,collect)
        else:
            sch,pcb=inspect_copy(target)
    record=dict(name=s["project"],sources=s["files"],sch=sch,pcb=pcb,method=LIVE_METHOD,
                utc=datetime.now(timezone.utc).isoformat(),
                tool=next(l.strip() for l in command("--help").splitlines() if l.strip().startswith("JLCEDA Pro ")))


    if raw:
        record["gbl_sha256"]=hashlib.sha256(raw).hexdigest()
    return record,raw


def capacitance(value):
    """Convert explicit SI units to nF. Never infer units from a reference or order code."""
    match=re.fullmatch(r"([0-9]+(?:[.][0-9]+)?)\s*([pnuμµm])F",value.strip())
    if not match:
        return None
    result=float(match[1])*{"p":.001,"n":1,"u":1000,"μ":1000,"µ":1000,"m":1e6}[match[2]]
    return round(result,9) if result>0 and math.isfinite(result) else None


def recognize(s,db,findings):
    models={}
    for ref,part in sorted(s["parts"].items()):
        mpn=part["Manufacturer Part"]
        m=db["devices"].get(mpn)
        if not m:
            # Keep unsupported parts visible, including a renamed IC or crystal.
            if not mpn or re.match(r"^(?:U|IC|Y|X)\d",ref) or any(
                re.fullmatch(r"VDD.*|VSS.*|VIN|VOUT|VCC|.*OSC_IN|.*OSC_OUT",name)
                for pin,name in s["names"].items() if pin.startswith(ref+".")):
                findings.append(["NO_MODEL",ref])
            continue
        if not (part["Manufacturer"]==m["manufacturer"] and part["Supplier Part"]==m["code"]
                and part["Supplier Footprint"]==m["package"]):
            findings.append(["PART_ID",ref])
            continue
        mismatch=[ref+"."+n for n,label in m["pins"].items() if s["names"].get(ref+"."+n)!=label]
        if mismatch:
            findings.append(["PIN_ROLE",", ".join(mismatch)])
            continue
        models[ref]=m
    return models


def decoupler(pin,ret,expected,nets,pads,caps,graph):
    options=[]
    rail=nets[pin]
    for ref,c in caps.items():
        pos=c["pad"]
        if c["net"]!=rail or pads[pos][1]!=pads[pin][1]:
            continue
        dist=pads[pin][2].centroid.distance(pads[pos][2].centroid)*MM
        options.append((round(dist,5),ref))
    row=dict(pin=pin,rail=rail,ground=ret,expected_nf=expected,issues=[])
    if not options:
        row["issues"].append("NO_CAP")
        return row
    candidates=sorted(options)
    dist,ref=candidates[0]
    c=caps[ref]
    if len(candidates)>1 and candidates[1][0]==dist:
        row["issues"].append("AMBIGUOUS")
    supply=branch(graph,pin,{c["pad"]}).get(c["pad"],[])
    loop=paired(graph,c["return_pad"],ret)
    row.update(candidate=ref,mm=dist,nf=c["nf"],supply=supply,returns=[[list(left),list(right)] for left,right in loop[:1]])
    if not supply:
        row["issues"].append("NO_DIRECT_COPPER")
    if not loop:
        row["issues"].append("RETURN_UNPROVEN")
    if expected and c["nf"]!=expected:
        row["issues"].append("VALUE_REVIEW")
    return row


def clock(s,ref,m,models,caps,db,findings):
    pins=[ref+"."+str(n) for n in m["osc"]]
    nets=s["nets"]
    pair=[nets[p] for p in pins]
    out=dict(controller=ref,pins=pins,nets=pair,state="unresolved")
    if not any(pair):
        out.update(state="unconnected")
        return out
    def fail(code):
        findings.append([code,ref])
        return out
    if not all(pair) or pair[0]==pair[1]:
        return fail("OSC_NETWORK")
    crystals=[r for r,spec in models.items() if spec["kind"]=="crystal"
              and {nets[r+".1"],nets[r+".2"]}==set(pair)]
    if len(crystals)!=1:
        return fail("NO_CRYSTAL_MODEL")
    y=crystals[0]
    h=models[y]["clock"]
    if s["parts"][y]["Value"]!=str(h["mhz"])+"MHz":
        return fail("FREQUENCY")
    out.update(crystal=y,cl_pf=h["cl_pf"])
    loads=[]
    for net in pair:
        matches=[c for c in caps.values() if c["net"]==net]
        if len(matches)!=1 or list(nets.values()).count(net)!=3:
            return fail("OSC_NETWORK")
        loads.append(matches[0])
    a,b=[c["nf"]*1000 for c in loads]
    out.update(cap_pins=[c["pad"] for c in loads],load_pf=[a,b],
               needed_stray_pf=round(h["cl_pf"]-a*b/(a+b),4))
    if min(a,b)<5 or max(a,b)>25:
        findings.append(["TYPICAL_LOAD",y])
    if a!=b or out["needed_stray_pf"]<=0:
        return fail("OSC_LOAD")
    out.update(state="nominal",gain=gain(m["gm_min_ms"],h["esr_max_ohm"],h["mhz"],
                                          h["c0_max_pf"],h["cl_pf"]))
    if not out["gain"]["above_five"]:
        findings.append(["LOW_GAIN",y])
    findings.append(["MEASURE_CLOCK",y])
    return out


def regulator(ref,m,s,caps,geometry,issues):
    def pin(key):
        return ref+"."+str(m[key])
    nets=s["nets"]
    inp,out=pin("vin"),pin("vout")
    ret=ref+"."+str(m["grounds"][0])
    result=dict(ref=ref,source=out,vin=nets[inp],vout=nets[out],bypass=[],cases=[])
    def stop(code):
        issues.append([code,ref])
        return result
    if not all(nets[x] for x in (inp,out,ret)) or len({nets[inp],nets[out],nets[ret]})!=3:
        return stop("LDO_DOMAINS")
    if "tab_alias" in m and nets[pin("tab_alias")]!=nets[out]:
        return stop("OUTPUT_ALIAS")
    if "enable" in m and (nets[pin("enable")]!=nets[inp] or nets[pin("nc")]):
        return stop("ENABLE_REVIEW")
    params=m["thermal"]
    result["test_note"]=m.get("test_note","")
    result["limit_type"]=m.get("limit_type","recommended")
    result["limit_c"]=params["tj_limit_c"]
    result["cases"]=[thermal(params,5,int(current),25) for current in params["dropout_max_v"]]
    issues.append(["LDO_TEST",ref])
    if not geometry:
        return result
    graph,pads=geometry
    for endpoint in (inp,out):
        # Board-level candidates only. Separate bulk from small HF bypass parts.
        eligible={r:c for r,c in caps.items() if c["nf"]>=1000
                  and c["net"]==nets[endpoint] and branch(graph,endpoint,{c["pad"]})}
        row=decoupler(endpoint,ret,None,nets,pads,eligible,graph)
        row.update(budget_uf=m["budget_uf"],effective_uf=None,retention_pct=None)
        if "candidate" in row and m["budget_uf"]:
            part=s["parts"][row["candidate"]]
            tol=re.fullmatch(r"±([0-9]+(?:[.][0-9]+)?)%",part["Tolerance"])
            if tol and float(tol[1])<100:
                row["retention_pct"]=round(100*m["budget_uf"]/(row["nf"]/1000*(1-float(tol[1])/100)),3)
                if row["retention_pct"]>100:
                    row["issues"].append("CAP_BUDGET")
            else:
                row["issues"].append("TOLERANCE")
        result["bypass"].append(row)
        issues.extend([code,endpoint] for code in row["issues"])
    return result


def analyze(s,db,record=None,loads=None):
    issues=[]
    live=verify_cli(s,record) if record is not None else None
    if not live:
        issues.append(["NO_CLI",s["project"]])
    elif live["errors"] or live["pcb"] or live["rat"]:
        issues.append(["EDA_ERRORS",s["project"]])
    inactive={r["layerId"]:r["layerName"] for r in records(s["board"],"LAYER").values()
              if r["layerType"] in ("SIGNAL","PLANE") and not r["use"]}
    disabled=Counter(t["layerId"] for t in records(s["board"],"LINE").values()
                     if t["layerId"] in inactive)
    for layer,num in sorted(disabled.items()):
        issues.append(["INACTIVE_TRACKS",f"{inactive[layer]} × {num}"])
    models=recognize(s,db,issues)
    parts=s["parts"]
    nets=s["nets"]
    pins=defaultdict(list)
    for p,n in sorted(nets.items()):
        pins[p.rsplit(".",1)[0]].append(p)
    grounds={nets[r+"."+str(num)] for r,m in models.items() for num in m.get("grounds",[])}
    ground=next(iter(grounds)) if len(grounds)==1 else ""
    labeled={n for n in nets.values() if n.upper() in ("GND","DGND","AGND","VSS")}
    if labeled and labeled!={ground}:
        ground=""
    rails=set()
    for r,m in models.items():
        for num,_,_ in m.get("bypass",[]):
            rails.add(nets[r+"."+str(num)])
        if m["kind"]=="ldo":
            rails.update(nets[r+"."+str(m[key])] for key in ("vin","vout"))
    if not ground or ground in rails:
        if rails:
            issues.append(["GROUND_DOMAIN",", ".join(sorted(grounds)) or "—"])
        ground=""
    caps={}
    if ground:
        for r,part in sorted(parts.items()):
            nf=capacitance(part["Value"])
            if not nf or len(pins[r])!=2:
                continue
            a,b=pins[r]
            if nets[a]==ground:
                a,b=b,a
            if nets[a] and nets[a]!=ground and nets[b]==ground:
                caps[r]=dict(pad=a,return_pad=b,net=nets[a],nf=nf)
    geometry=None
    if ground:
        try:
            require(s["layers"]==[1,2],"Dual-layer only")
            board=s["board"]
            require(not any(records(board,k) for k in ("ARC","CARC","FILL","REGION","SOLIDREGION")),
                    "Unsupported geometry")
            pads=physical_pads(board,s["footprints"])
            require(all(k in pads for k in nets if not k.endswith(".0")),"Missing physical pad")
            geometry=copper(board,pads,ground),pads
        except (ValueError,KeyError,IndexError,TypeError,NotImplementedError):
            issues.append(["GEOMETRY_REVIEW",s["project"]])
    clocks=[]
    regulators=[]
    bypass=[]
    targets=defaultdict(list)
    sources=defaultdict(list)
    for r,m in models.items():
        if not ground:
            continue
        if m["kind"]=="ldo":
            reg=regulator(r,m,s,caps,geometry,issues)
            regulators.append(reg)
            sources[reg["vout"]].append(reg)
        if "osc" in m:
            clocks.append(clock(s,r,m,models,caps,db,issues))
        for supply,ret,expected in m.get("bypass",[]):
            p,q=r+"."+str(supply),r+"."+str(ret)
            if not nets[p] or nets[p]==ground or nets[q]!=ground:
                issues.append(["SUPPLY_DOMAIN",p])
                continue
            if supply in m.get("proxy",[]) and nets[p]!=nets[r+"."+str(m["vdd_reference"])]:
                issues.append(["VBAT_MODE",p])
                continue
            targets[nets[p]].append(p)
            if "mode_pin" in m:
                mode=r+"."+str(m["mode_pin"])
                drivers=[k for k,spec in models.items() if spec["kind"]=="ldo"
                         and nets[k+"."+str(spec["vout"])]==nets[p]]
                if nets[mode]!=nets[p] or len(drivers)!=1 or models[drivers[0]]["nominal_v"]!=3.3:
                    issues.append(["V3_MODE",mode])
                else:
                    targets[nets[p]].append(mode)
            if geometry:
                row=decoupler(p,q,expected,nets,geometry[1],caps,geometry[0])
                row.update(role=s["names"][p],proxy=supply in m.get("proxy",[]))
                bypass.append(row)
    uses=Counter(row.get("candidate") for row in bypass if row.get("supply"))
    for row in bypass:
        if row.get("supply") and uses[row["candidate"]]>1:
            row["issues"].append("SHARED")
        issues.extend([code,row["pin"]] for code in row["issues"])
    routes={}
    for net,consumers in sorted(targets.items()):
        regs=sources[net]
        if len(regs)!=1 or not regs[0]["cases"]:
            issues.append(["SOURCE_UNKNOWN",net])
            continue
        if not geometry:
            continue
        source=regs[0]["source"]
        try:
            paths=rail_tree(s["board"],geometry[1],net,db["assumptions"],source,consumers,ground)
        except (KeyError,ValueError,TypeError,IndexError):
            issues.append(["PATH_REVIEW",net])
            continue
        reg=regs[0]["ref"]
        src_gnd=reg+"."+str(models[reg]["grounds"][0])
        for pin,route in paths.items():
            sink=next((x["ground"] for x in bypass if x["pin"]==pin),None)
            if sink is None:
                owner=pin.rsplit(".",1)[0]
                sink=owner+"."+str(models[owner]["grounds"][0])
            route["ground_pins"]=[sink,src_gnd]
            route["ground_pair"]=[[list(left),list(right)] for left,right in paired(geometry[0],sink,src_gnd)[:1]]
            if not route["ground_pair"]:
                issues.append(["RETURN_UNPROVEN",pin])
        routes.update(paths)
    if not any(m["kind"]!="crystal" for m in models.values()):
        issues.append(["NO_TARGET",s["project"]])
    if loads is not None:
        require(isinstance(loads,dict) and all(type(v) in (int,float) for v in loads.values()),
                "Expected pin currents in mA")
    caps_by_role={r:("rail" if c["net"] in rails else "clock" if any(
        c["net"] in x["nets"] for x in clocks) else "other") for r,c in caps.items()}
    components={ref:dict(mpn=a["Manufacturer Part"],code=a["Supplier Part"],package=a["Supplier Footprint"],
                         value=a["Value"],role=models[ref]["kind"] if ref in models else
                         caps_by_role[ref]+"_capacitor" if ref in caps_by_role else "unmodeled")
                for ref,a in sorted(parts.items())}
    return dict(project=s["project"],sources=s["files"],layers=s["layers"],cli=live,
                components=components,pin_count=len(nets),nets=sorted(set(nets.values())-{""}),
                ground=ground,rails=sorted(rails-{""}),clocks=clocks,regulators=regulators,
                bypass=bypass,paths=routes,loads_ma=loads,
                forward_mv=supply_drop(routes,loads) if loads is not None else None,
                issues=issues,production_release=False)


def add_plane(s,result,db,record,raw):
    if not result["paths"]:
        return
    from ground_sheet import estimate
    live=verify_cli(s,record)
    require(raw and hashlib.sha256(raw).hexdigest()==record["gbl_sha256"],"Gerber evidence mismatch")
    require(not any(live[k] for k in ("pcb","errors","rat")),"Check live errors before modelling ground")
    try:
        sheet=estimate(s["board"],result,db["assumptions"],physical_pads(s["board"],s["footprints"]),raw)
    except ImportError as exc:
        raise ValueError("Install SciPy for the return plane model") from exc
    except (KeyError,TypeError,IndexError,ValueError,RuntimeError) as exc:
        result["issues"].append(["PLANE_REVIEW",str(exc)])
        return
    sheet.update(gbl_sha256=record["gbl_sha256"],utc=live["utc"])
    result["plane"]=sheet
    for pin,row in sheet.get("paths",{}).items():
        if not row["stable"]:
            result["issues"].append(["PLANE_UNSTABLE",pin])


def single(project,db,live=False,record=None,loads=None,plane=False):
    s=snapshot(project)
    raw=None
    if live:
        record,raw=sample(s,plane)
    result=analyze(s,db,record,loads)
    if plane:
        add_plane(s,result,db,record,raw)
    require(all(sha(s["root"]/f)==v for f,v in s["files"].items()), "Project changed during review")
    return result,record,raw


def suite(db):
    import contest_audit
    from package_pulse import native_files
    evidence=load(CLI)["projects"]
    gate=load(GATE)
    require(gate["exit_code"]==0,"Rule entry failed")
    projects=[]
    for project,_ in native_files():
        if project.suffix!=".eprj3":
            continue
        s=snapshot(project)
        inv=load(project.parent.parent/"evidence/inventory.json")
        require(inv["source_sha256"]==next(h for f,h in s["files"].items() if f.endswith(".epcb2"))
                and connected(s["nets"])==inventory_pins(inv)
                and {r["ref"] for r in inv["components"]}==s["parts"].keys()
                and len(s["layers"])==inv["layers"],"Inventory drift")
        require(gate["pcbs"][s["project"]]==inv["source_sha256"],"Rule entry snapshot drift")
        board=analyze(s,db,evidence[project.stem])
        if board["paths"]:
            folder=INDEX.parent/"electrical-planes"
            add_plane(s,board,db,load(folder/(project.stem+".json")),(folder/(project.stem+".GBL")).read_bytes())
            require(board.get("plane",{}).get("paths"),"Missing Gerber plane results")
        board["rules"]={stage:contest_audit.select(inv,stage) for stage in ("schematic","final")}
        require(not any(p["unresolved"] for p in board["rules"].values()),"Unresolved classification")
        projects.append(board)
    require(len(projects)==len(evidence)==5,"Incomplete archive")
    return projects


def attach_points(report,points):
    """Accept explicit, traceable effective-capacitance points, without extrapolation."""
    require(isinstance(points,list) and points,"Provide a list of capacitor points")
    selected={r["candidate"]:r for reg in report["regulators"] for r in reg["bypass"]
              if r.get("candidate") and not r["issues"]}
    digest=next(v for k,v in report["sources"].items() if k.endswith(".epcb2"))
    seen=set()
    for point in points:
        ref=point["ref"]
        require(ref in selected and point["pcb_sha256"]==digest,"Unbound capacitor point")
        part=report["components"][ref]
        require(point["mpn"]==part["mpn"] and point["mpn"] and point["net"]==selected[ref]["rail"],
                "Capacitor MPN or rail mismatch")
        for k in ("source","conditions"):
            require(isinstance(point[k],str) and point[k].strip(),"Missing point evidence")
        v,t,c=[point[k] for k in ("voltage_v","temperature_c","min_effective_uf")]
        require(all(type(x) in (int,float) and math.isfinite(x) for x in (v,t,c))
                and v>0 and t>=-273.15 and c>=0 and (ref,v,t) not in seen,"Invalid or duplicate point")
        seen.add((ref,v,t))
        row=selected[ref]
        limit=row["budget_uf"]
        row.setdefault("points",[]).append(dict(point,below_budget=None if limit is None else c<limit))
        if limit is not None and c<limit:
            report["issues"].append(["CAP_BUDGET",ref])


def build(boards,db,archived=False):
    return dict(schema=1,models_sha256=sha(LIB),assumptions=db["assumptions"],
                evidence=db["evidence"],boards=boards,production_release=False,
                suite_evidence={"cli":sha(CLI),"gate":sha(GATE)} if archived else None)


def render(data):
    # Keep project-provided strings in JSON, never in executable markup.
    payload=json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    return TEMPLATE.read_text("utf8").replace("@@REPORT@@",payload.replace("<","\\u003c"))


def suite_check(data):
    require(load(INDEX)==data,"Stale suite evidence")
    require(HTML.read_text("utf8")==render(data),"Stale electrical report page")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path,nargs="?",help=".eprj3 or its containing folder")
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--check",action="store_true",help="Recompute the five archived projects offline")
    group.add_argument("--refresh-suite",action="store_true",help="Rebuild derived suite JSON and HTML")
    group.add_argument("--discover",action="store_true",
                       help="Discover unapproved candidate part models from the JLCEDA library")
    parser.add_argument("--live",action="store_true",help="Run JLCEDA Pro CLI in a private copy")
    parser.add_argument("--plane",action="store_true",help="Compare DC ground pour meshes (requires --live and SciPy)")
    parser.add_argument("--out",type=Path,help="New directory for a single project's HTML and JSON")
    parser.add_argument("--loads",type=Path,help="JSON mapping of pins on a single rail to test currents (mA)")
    parser.add_argument("--cap-points",type=Path,help="JSON list of part-specific lower bounds")
    parser.add_argument("--lcsc",action="append",default=[],help="LCSC code to discover (repeatable)")
    parser.add_argument("--device",action="append",default=[],help="Manufacturer Part to discover (repeatable)")
    parser.add_argument("--value",action="append",default=[],help="Value to discover (repeatable)")
    args=parser.parse_args()
    selectors=[{"kind":kind,"value":value.strip()} for kind,values in
               (("lcsc",args.lcsc),("device",args.device),("value",args.value))
               for value in values if value.strip()]
    db=load(LIB)
    if args.discover:
        import eda_driver
        import part_discover
        if not args.project or not args.out:
            parser.error("Specify a project and --out NEW_DIRECTORY for --discover")
        if any((args.live,args.plane,args.loads,args.cap_points)):
            parser.error("--discover does not accept --live, --plane, --loads or --cap-points")
        root=args.project.resolve()
        eprj3=root if root.is_file() else None
        if eprj3 is None:
            matches=list(root.glob("*.eprj3"))
            require(len(matches)==1,"Select a single .eprj3 project for --discover")
            eprj3=matches[0]
        s=snapshot(args.project)
        with eda_driver.session(eprj3) as sess:
            report=part_discover.discover(s,db,part_discover.LibraryClient(sess),selectors)
        target=part_discover.write_report(report,args.out)
        print(target)
        print("Discovery draft:",json.dumps(report["counts"],ensure_ascii=False),
              "| pending human approval | profile unchanged | HOLD")
        return
    elif args.refresh_suite or args.check:
        if any((args.project,args.live,args.out,args.loads,args.cap_points,args.plane,selectors)):
            parser.error("Use a project for --out, --live, --loads, --plane or --cap-points")
        data=build(suite(db),db,True)
        if args.refresh_suite:
            INDEX.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf8",newline="\n")
            HTML.write_text(render(data),encoding="utf8",newline="\n")
        suite_check(data)
    else:
        if selectors:
            parser.error("--lcsc/--device/--value are only valid with --discover")
        if not args.project or not args.out:
            parser.error("Specify a project and --out NEW_DIRECTORY")
        require(not args.out.exists(),"Use a new output directory")
        root=args.project.resolve()
        if root.is_file():
            root=root.parent
        require(not args.out.resolve().is_relative_to(root),"Keep output outside the input project")
        if args.plane and not args.live:
            parser.error("--plane requires --live for a matching bottom Gerber")
        board,record,raw=single(args.project,db,args.live,loads=load(args.loads) if args.loads else None,
                            plane=args.plane)
        if args.cap_points:
            attach_points(board,load(args.cap_points))
        data=build([board],db)
        files={"index.html":render(data),"report.json":json.dumps(data,indent=2,ensure_ascii=False)}
        if record:
            files["cli.json"]=json.dumps(record,indent=2,ensure_ascii=False)
        args.out.mkdir(parents=True)
        if raw:
            (args.out/"Gerber_BottomLayer.GBL").write_bytes(raw)
        for f,value in files.items():
            with (args.out/f).open("x",encoding="utf8",newline="\n") as out:
                out.write(value)
    for b in data["boards"]:
        print(b["project"],"|",b["pin_count"],"pins |",len(b["bypass"]),"bypass candidates |",
              len(b["paths"]),"paths |",len(b["issues"]),"review items | HOLD")
    print("Review generated or verified. No production approval.")


if __name__=="__main__":
    try:
        main()
    except (ValueError,KeyError,TypeError,OSError,IndexError,RuntimeError) as exc:
        raise SystemExit("Electrical review blocked: "+str(exc))
