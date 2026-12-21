"""Shared electrical models. SI inputs unless the field name specifies units."""
from collections import defaultdict
import json
from math import isfinite, pi

from shapely import LineString, Point

from contest_pins import require, records
from pulse_geometry import MM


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


def rail_tree(board, pads, rail, model, root, targets, ground):
    """Cut traces at pad boundaries, T junctions and vias. Collapse equipotential lands.

    Requires tree-shaped positive rails. A loop, gap or unhandled
    shape is a review error. Never route a fictitious shortest path through a plane.
    """
    require(not any(records(board,k) for k in ("ARC","CARC","FILL","REGION","SOLIDREGION"))
            and all(v["netName"]==ground for v in records(board,"POUR").values()),
            "Unsupported rail geometry")
    layer_info=stack(board)
    rho=model["rho_ohm_m"]
    lands={p:(l,g) for p,(name,l,g) in pads.items() if name==rail}
    vias={k:v for k,v in records(board,"VIA").items() if v["netName"]==rail}
    lines={k:(t,LineString([(t[k+"X"],t[k+"Y"]) for k in ("start","end")])) for k,t in records(board,"LINE").items() if t["netName"]==rail}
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
    require(root in lands and set(targets)<=lands.keys(), "Unknown rail endpoints")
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
