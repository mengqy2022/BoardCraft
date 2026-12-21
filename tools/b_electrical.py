"""Read-only B R2 HSE, AMS1117 and single-load positive-rail screening."""
import argparse
from collections import defaultdict
import json
from math import isfinite, pi

from shapely import Point

import b_revision as br
from contest_pins import attrs, load, native, records, require, sha
from live_transfer import validate
from pulse_geometry import MM, physical_pads

EV = br.FOLDER/"evidence"
PCB = br.FOLDER/"BoardCraft_B_R2/pcb/PCB1.epcb2"
PROFILE = br.ROOT/"profiles/b-electrical.json"
REPORT = EV/"electrical.json"
WEB = br.ROOT/"review/b-electrical-data.js"
PINS = {"5V": ("J1.1", ["U2.3"]),
        "3V3": ("U2.4", ["U1.1", "U1.9", "U1.24", "U1.36", "U1.48", "U3.16", "U3.4"])}
HOLD = ["HSE_LOAD", "HSE_START_DRIVE", "LDO_STABILITY", "LOAD_RETURN_THERMAL", "ASSEMBLY_STAGE"]


def gain(gm_ms, esr_ohm, mhz, c0_pf, cl_pf):
    require(all(isfinite(v) and v > 0 for v in (gm_ms, esr_ohm, mhz, c0_pf, cl_pf)), "Bad HSE input")
    critical = 4 * esr_ohm * (2*pi*mhz*1e6)**2 * ((c0_pf+cl_pf)*1e-12)**2 * 1e3
    ratio = gm_ms / critical
    return dict(critical_ms=round(critical,6), ratio=round(ratio,3), above_five=ratio > 5)


def crystal(hse, cap_pf, stray_pf):
    """Only the matched nominal load is used for AN2867's gm criterion."""
    require(isfinite(cap_pf) and cap_pf > 0 and isfinite(stray_pf) and 0 <= stray_pf < hse["cl_pf"],
            "Bad load capacitance")
    target = hse["cl_pf"]
    tol = hse["tolerance_percent"]/100
    load = stray_pf + cap_pf/2
    return dict(cap_pf=cap_pf, stray_pf=stray_pf, load_pf=round(load,4),
                delta_pf=round(load-target,4), equal_cap_pf=round(2*(target-stray_pf),4),
                interval_pf=[round(stray_pf+cap_pf/2*(1+s*tol),4) for s in (-1,1)],
                within_typical=hse["typical_min_pf"] <= cap_pf <= hse["typical_max_pf"])


def thermal(reg, vin, ma, ambient):
    # Keep the input voltage at U2.3 distinct from the voltage at the connector.
    point = str(ma)
    require(isfinite(vin) and reg["vin_min"] <= vin <= reg["vin_max"]
            and isfinite(ambient) and -40 <= ambient <= 125
            and point in reg["dropout_max_v"], "Uncharacterized regulator scenario")
    loss = ((vin-reg["vout_min"])*ma + vin*reg["iq_max_ma"])/1000
    rise = loss*reg["theta_c_w"]
    tj = ambient+rise
    return dict(vin_v=vin, current_ma=ma, ambient_c=ambient,
                dropout_margin_mv=round((vin-reg["vout_max"]-reg["dropout_max_v"][point])*1000,3),
                loss_w=round(loss,5), estimate_c=round(tj,3),
                headroom_c=round(reg["tj_limit_c"]-tj,3), over_limit=tj>reg["tj_limit_c"])


def devices(board, library, profile):
    ids = attrs(board,"Device")
    parts = {ref:library[ids[k]]["META","META"]["attributes"]
             for k,ref in attrs(board,"Designator").items()}
    result = {}
    for ref, spec in profile["parts"].items():
        actual = parts[ref]
        require(all(actual.get(key)==v for key,v in spec.items()), "Part mismatch "+ref)
        result[ref] = {k:actual[k] for k in spec}
    return result


def validate_nets(nets):
    for rail, (start, ends) in PINS.items():
        require(all(nets.get(pin)==rail for pin in [start,*ends]), "Supply endpoints "+rail)
    for name, pins in [("OSC_IN",["Y1.1","C5.1","U1.5"]),("OSC_OUT",["Y1.2","C6.1","U1.6"])]:
        require({p for p,n in nets.items() if n==name} == set(pins), "Crystal endpoints "+name)
    for cap, rail in [("C5","OSC_IN"),("C6","OSC_OUT"),("C8","5V"),("C9","3V3")]:
        require(nets[cap+".1"]==rail and nets[cap+".2"]=="GND","Capacitor return "+cap)
    require(nets["U2.2"]=="3V3" and nets["U2.1"]=="GND", "Regulator return")


def stack(board):
    layers={json.loads(k)[1]:r for k,r in records(board,"LAYER_PHYS").items()}
    require(all(layers[l]["thickness"]>0 for l in (1,2,361)) and layers[361]["material"]=="FR4"
            and layers[1]["zIndex"] < layers[361]["zIndex"] < layers[2]["zIndex"],
            "Missing layer data")
    copper=[round(layers[l]["thickness"]*MM*1000,4) for l in (1,2)]
    return dict(copper_um=copper, via_span_mm=round(layers[361]["thickness"]*MM+sum(copper)/2000,6))


def trace_mohm(rho, length_mm, width_mm, um):
    """DC resistance in milliohms for a uniform rectangular copper trace."""
    require(all(isfinite(x) and x > 0 for x in (rho,length_mm,width_mm,um)), "Invalid copper dimensions")
    return rho*1e9*length_mm/(width_mm*um)


def via_mohm(rho, length_mm, hole_mm, plating_um):
    require(all(isfinite(x) and x > 0 for x in (rho,length_mm,hole_mm,plating_um)), "Invalid barrel dimensions")
    wall=plating_um/1000
    return rho*1e6*length_mm/(pi*wall*(hole_mm+wall))


def rail_tree(board, pads, rail, model):
    """Cut traces at pad boundaries, T junctions and vias. Collapse equipotential lands.

    The saved B design has tree-shaped positive rails. A loop, gap or unhandled
    shape is a review error. Never route a fictitious shortest path through a plane.
    """
    require(not any(records(board,k) for k in ("ARC","CARC","FILL","REGION","SOLIDREGION"))
            and all(v["netName"]=="GND" for v in records(board,"POUR").values()),
            "Unsupported rail geometry")
    layer_info=stack(board)
    rho=model["rho_ohm_m"]
    lands={p:(l,g) for p,(name,l,g) in pads.items() if name==rail}
    vias={k:v for k,v in records(board,"VIA").items() if v["netName"]==rail}
    lines={k:(t,br.trace(t)) for k,t in records(board,"LINE").items() if t["netName"]==rail}
    graph=defaultdict(list)
    nodes=defaultdict(set)
    def node(layer,xy):
        return (layer,round(xy[0],6),round(xy[1],6))
    def connect(a,b,row):
        graph[a].append((b,row))
        graph[b].append((a,row))
    for k,(t,line) in lines.items():
        layer=t["layerId"]
        require(layer in (1,2) and line.length>0, "Unsupported layer or length")
        nodes[layer].update(line.coords)
    for k,v in vias.items():
        require(v["viaType"]=="NORMAL","Unsupported via")
        xy=(v["centerX"],v["centerY"])
        for l in (1,2):
            nodes[l].add(xy)
        resistance=via_mohm(rho,layer_info["via_span_mm"],v["holeDiameter"]*MM,model["barrel_um"])
        connect(node(1,xy),node(2,xy),dict(id=k,via=list(xy),r_mohm=resistance))
    for k,(t,line) in lines.items():
        layer=t["layerId"]
        for other,second in lines.values():
            if t is other or layer!=other["layerId"]:
                continue
            cross=line.intersection(second)
            if not cross.is_empty:
                require(cross.geom_type=="Point", "Overlapping positive traces")
                nodes[layer].add(tuple(cross.coords[0]))
    for k,(t,line) in lines.items():
        layer=t["layerId"]
        local={p:g for p,(l,g) in lands.items() if l in (12,layer) and g.intersects(line)}
        points=[Point(xy) for xy in nodes[layer] if line.distance(Point(xy))<1e-6]
        for g in local.values():
            cross=g.boundary.intersection(line)
            if not cross.is_empty:
                require(cross.geom_type in ("Point","MultiPoint"), "Trace along pad boundary")
                points.extend(getattr(cross,"geoms",[cross]))
        points=sorted(set(round(line.project(p),7) for p in points))
        def key(p):
            pins=[pin for pin,g in local.items() if g.distance(p)<1e-5]
            require(len(pins)<=1, "Touching lands")
            return pins[0] if pins else node(layer,p.coords[0])
        for start,stop in zip(points,points[1:]):
            a,b=line.interpolate(start),line.interpolate(stop)
            u,v=key(a),key(b)
            if u==v or stop-start<1e-6:
                continue
            length=(stop-start)*MM
            resistance=trace_mohm(rho,length,t["width"]*MM,layer_info["copper_um"][layer-1])
            connect(u,v,dict(id=k,layer=layer,width_mil=t["width"],mm=length,r_mohm=resistance,
                             xy=[[round(p.x,4),round(p.y,4)] for p in (a,b)]))
    root,targets=PINS[rail]
    path={root:[]}
    queue=[root]
    for u in queue:
        for v,row in graph[u]:
            if v in path:
                continue
            path[v]=path[u]+[row]
            queue.append(v)
    require(set(lands)<=path.keys() and set(graph)==path.keys(), "Open supply tree "+rail)
    require(sum(map(len,graph.values()))==2*(len(path)-1), "Parallel supply paths "+rail)
    require(all(len(es)>1 or isinstance(n,str) for n,es in graph.items()), "Unterminated rail "+rail)
    out={}
    for pin in targets:
        rows=path[pin]
        out[pin]=dict(source=root,rail=rail,mm=round(sum(t.get("mm",0) for t in rows),4),
                      vias=sum("via" in t for t in rows),
                      r_mohm=round(sum(t["r_mohm"] for t in rows),5),
                      segments=[{k:round(v,7) if isinstance(v,float) else v for k,v in t.items()} for t in rows])
    return out


def supply_drop(routes, currents_ma):
    """Sum loads on the shared sections of a single positive tree. No return model."""
    require(currents_ma and set(currents_ma) <= routes.keys(), "Unknown load")
    require(len({routes[p]["rail"] for p in currents_ma}) == 1, "Mixed supply domains")
    def key(row):
        return (row["id"],str(row.get("xy",row.get("via"))))
    currents=defaultdict(float)
    for pin,ma in currents_ma.items():
        require(isfinite(ma) and ma>=0,"Invalid current")
        for row in routes[pin]["segments"]:
            currents[key(row)]+=ma
    return {pin:round(sum(currents[key(r)]*r["r_mohm"]/1000
                          for r in routes[pin]["segments"]),6) for pin in currents_ma}


def evaluate():
    revision=br.verify()
    live=validate(br.FOLDER,load(EV/"electrical-cli.json")["B_R2"])
    gate=load(EV/"electrical-gate.json")
    require(gate["exit_code"]==0 and gate["pcb_sha256"]==sha(PCB),"Rule entry gate stale")
    profile=load(PROFILE)
    _,board,footprints=native(PCB,"PCB","FOOTPRINT")
    parts=devices(board,native(PCB,"PCB","DEVICE")[2],profile)
    require(len(parts)==7 and profile["parts"]["U2"]["Supplier Part"]=="C2891839", "Regulator model")
    pads=physical_pads(board,footprints)
    validate_nets({p:n for p,(n,_,_) in pads.items()})
    h=profile["hse"]
    cap=float(parts["C5"]["Value"].removesuffix("pF"))
    require(parts["C5"]==parts["C6"] and parts["C8"]==parts["C9"]
            and parts["C5"]["Tolerance"]==f'±{h["tolerance_percent"]}%'
            and parts["Y1"]["Value"]==f'{h["mhz"]}MHz',"Review component model")
    ratio=gain(h["gm_min_ms"],h["esr_max_ohm"],h["mhz"],h["c0_max_pf"],h["cl_pf"])
    routes={}
    for net in PINS:
        routes.update(rail_tree(board,pads,net,profile["assumptions"]))
    shared={"U1.9":10,"U3.16":20}
    thermal_cases=[thermal(profile["ldo"],v,i,t) for v in (4.75,5,5.25)
                   for i in (100,500,1000) for t in (25,50,70)]
    return dict(schema=1,pcb=revision["sources"]["pcb/PCB1.epcb2"],profile_sha256=sha(PROFILE),
                evidence={n:sha(EV/n) for n in ("electrical-gate.json","electrical-cli.json")},
                cli=live, stack=stack(board), inputs=profile, nominal_gain=ratio,
                crystal_cases=[crystal(h,c,s) for c in (18,20,22,24,27,cap) for s in (3,5,8,10)],
                thermal_cases=thermal_cases, routes=routes,
                shared_example_ma=shared, shared_example_mv=supply_drop(routes,shared),
                unresolved=HOLD, production_release=False)


def web_payload(data):
    return "window.bElectrical="+json.dumps(data,ensure_ascii=False,separators=(",",":"))+";\n"


def check(data=None):
    data=data if data is not None else evaluate()
    require(data==load(REPORT),"Electrical evidence stale")
    require(WEB.read_text("utf8")==web_payload(data),"Electrical page stale")
    return data


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check",action="store_true")
    group.add_argument("--write",action="store_true",help="Regenerate derived report and browser data only")
    group.add_argument("--require-ready",action="store_true",help="Exit 2 while unresolved checks remain")
    parser.add_argument("--loads",type=json.loads,help='Single-rail currents in mA, e.g. {"U1.9":10,"U3.16":20}')
    args=parser.parse_args()
    data=evaluate()
    if args.write:
        REPORT.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf8",newline="\n")
        WEB.write_text(web_payload(data),encoding="utf8",newline="\n")
    check(data)
    if args.loads is not None:
        require(isinstance(args.loads,dict) and all(type(v) in (float,int) for v in args.loads.values()),
                "Expected pin to mA mapping")
        print("Positive rail only (mV)",supply_drop(data["routes"],args.loads))
    print("B R2 | matched-load gain",data["nominal_gain"]["ratio"],"|",
          len(data["routes"]),"positive paths | HOLD",", ".join(data["unresolved"]))
    if args.require_ready and not data["production_release"]:
        raise SystemExit(2)


if __name__=="__main__":
    main()
