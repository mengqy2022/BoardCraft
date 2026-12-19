"""Independent geometry review for Pulse R1 and R2. Dimensions in the native files are mil.
This reader deliberately supports only this straight-edged two-layer board.
"""
from collections import defaultdict, deque
from itertools import combinations
import json
import math
from shapely import Point, LineString, Polygon, box, union_all, STRtree
from shapely.affinity import translate, rotate, scale
from contest_pins import attrs, native, records, require, sha

MM = 0.0254
# Conservative half-extents, including nominal bodies from library layer 48.
BODY = {"USB1": (176, 184), "U1": (58, 32), "U2": (139, 139), "LED1": (99, 99),
        "J": (200, 50), "SW": (101, 101), "D": (24, 16), "C": (32, 17), "R": (32, 17)}
DECOUPLING = {"U1.1": ("C2", "U1.2"), "U1.5": ("C4", "U1.2"),
              "U2.1": ("C8", "U2.8"), "U2.9": ("C9", "U2.8"), "U2.24": ("C5", "U2.23"),
              "U2.36": ("C6", "U2.35"), "U2.48": ("C7", "U2.47")}


def pad_shape(shape):
    a, b = shape["width"]/2, shape["height"]/2
    kind = shape["padType"]
    if kind == "RECT":
        return box(-a, -b, a, b)
    if kind == "ELLIPSE" or (kind == "OVAL" and a == b):
        return scale(Point(0, 0).buffer(1, 32), a, b)
    require(kind == "OVAL", f"Unsupported pad {kind}")
    r = min(a, b)
    return LineString([(-a+r, -b+r), (a-r, b-r)]).buffer(r, 32)


def physical(path):
    _, board, footprints = native(path, "PCB", "FOOTPRINT")
    refs, fps = attrs(board, "Designator"), attrs(board, "Footprint")
    bodies, positions = {}, {}
    for i, c in records(board, "COMPONENT").items():
        r = refs[i]
        require(c["layerId"] == 1 and c["angle"] % 90 == 0, f"Unsupported placement {r}")
        a, b = BODY.get(r, BODY.get(r.rstrip("0123456789"), (32, 17)))
        if r in {"C1", "C3", "C12"}:
            a, b = 40, 26
        g = box(-a, -b, a, b if r != "USB1" else 85)
        bodies[r] = translate(rotate(g, c["angle"], origin=(0, 0)), c["x"], c["y"])
        positions[r] = {k: c[k] for k in ("x", "y", "angle", "layerId", "locked")}
        positions[r]["footprint"] = fps[i]
    pads = physical_pads(board, footprints)
    return board, positions, pads, bodies


def physical_pads(board, footprints):
    """Read only copper pads, independent of board-specific component outlines."""
    refs, fps = attrs(board, "Designator"), attrs(board, "Footprint")
    pads = {}
    for key, row in records(board, "PAD_NET").items():
        _, i, n, pid = json.loads(key)
        c = board["COMPONENT", i]
        require(c["layerId"] == 1 and c["angle"] % 90 == 0, f"Unsupported placement {refs[i]}")
        p = footprints[fps[i]]["PAD", pid]
        require(str(p["num"]) == n, key)
        copper = translate(pad_shape(p["defaultPad"]), p["padOffsetX"], p["padOffsetY"])
        g = translate(rotate(copper, p["padAngle"], origin=(0, 0)), p["centerX"], p["centerY"])
        g = translate(rotate(g, c["angle"], origin=(0, 0)), c["x"], c["y"])
        name = f"{refs[i]}.{n}" + ("@" + pid if n == "0" else "")
        require(name not in pads, f"duplicate physical pad {name}")
        pads[name] = (row["padNet"], p["layerId"], g)
    return pads


def require_pad_gap(a, g, b, h):
    gap = g.distance(h)
    require(gap > 1e-9, f"Overlapping pads {a} / {b}")
    return gap


def measure(path):
    board, pos, pads, bodies = physical(path)
    edge, = [v for v in records(board, "POLY").values() if v["layerId"] == 11]
    require(edge["locked"] and edge["path"] == [100,100,"L",2300,100,2300,1900,100,1900,100,100], "Outline changed")
    bounds = box(100, 100, 2300, 1900)
    require({r for r in pos if pos[r]["locked"]} == {"J1","J2","J3","USB1"}, "Mechanical locks")
    for v in records(board, "PAD").values():
        r = "NPTH" + v["num"]
        require(v["locked"] and not v["plated"] and abs(v["hole"]["width"]*MM - 3.2) < .001, r)
        pos[r] = {"x": v["centerX"], "y": v["centerY"], "locked": True}
        bodies[r] = Point(pos[r]["x"], pos[r]["y"]).buffer(120)  # 6.096 mm screw head
    require(len(pos) == 40, "Expected 36 parts and four screw clearances")
    gaps, same, assembly, trials = [], {}, {}, {}
    for (a, (n, _, g)), (b, (m, _, h)) in combinations(pads.items(), 2):
        gap = require_pad_gap(a, g, b, h)
        gaps.append((gap, a, b))
        if n and n == m:
            same[f"{a} {b}"] = round(gap*MM, 4)
    for r in bodies:
        bodies[r] = union_all([bodies[r]] + [g for k, (_, _, g) in pads.items() if k.startswith(r+".")]).envelope
    for r, g in bodies.items():
        space, other = min((g.distance(h), s) for s, h in bodies.items() if s != r)
        copper = [p for k, (_, _, p) in pads.items() if k.startswith(r+".")]
        margin = min((p.distance(bounds.boundary) for p in copper), default=g.distance(bounds.boundary))
        require(all(bounds.contains(p) for p in copper), r)
        require(r == "USB1" or bounds.contains(g), f"Body off board {r}")
        assembly[r] = dict(neighbor=other, tool_gap_mm=round(space*MM, 4),
                           edge_mm=round(margin*MM, 4), box_mil=list(g.bounds))
    for pin, (cap, gnd) in DECOUPLING.items():
        net, _, a = pads[pin]
        b = pads[cap+".1"][2]
        require(net == pads[cap+".1"][0] and pads[gnd][0] == pads[cap+".2"][0] == "GND", pin)
        trial = LineString([a.centroid, b.centroid]).buffer(5)
        gap = min((trial.distance(g), k) for k,(n,_,g) in pads.items() if n != net)
        trials[pin] = dict(cap=cap, ground=gnd, length_mm=round(a.centroid.distance(b.centroid)*MM, 4),
                           direct_trial_gap_mil=round(gap[0],3), nearest=gap[1])
    grounds = {}
    for k,(n,l,g) in pads.items():
        if n != "GND" or l == 12:
            continue
        x,y = g.centroid.coords[0]
        for distance in range(24,105,2):
            for i in range(8):
                pt = Point(round(x + distance*math.cos(i*math.pi/4)), round(y + distance*math.sin(i*math.pi/4)))
                if not bounds.contains(pt.buffer(26)) or any(pt.distance(h) < (15 if m == n else 18.5) for m,_,h in pads.values()):
                    continue
                seg = LineString([(x,y),pt.coords[0]]).buffer(5)
                if all(m == n or seg.distance(h) >= 6 for m,_,h in pads.values()):
                    grounds[k] = list(pt.coords[0])
                    break
            if k in grounds:
                break
    return dict(pcb_sha256=sha(path), positions=pos, component_measurements=assembly,
                layers=[v["layerType"] for v in records(board,"LAYER").values() if v["use"]
                        and v["layerType"] in {"TOP","BOTTOM","SIGNAL","PLANE"}],
                physical_pads=len(pads), minimum_pad_gap_mil=list(min(gaps)), same_net_gap_mm=same,
                trial_supply=trials, candidate_ground_vias_mil=grounds)


def curve(path):
    """Approximate native POURED circular arcs in mil (pour coordinates use 10 mil)."""
    points = [tuple(path[:2])]
    i = 2
    while i < len(path):
        if path[i] == "L":
            i += 1
            continue
        if path[i] == "ARC":
            angle = math.radians(path[i+1])
            x, y = points[-1]
            u, v = path[i+2:i+4]
            i += 4
            if abs(math.sin(angle/2)) > 1e-6:
                cx = (x+u-(v-y)/math.tan(angle/2))/2
                cy = (y+v+(u-x)/math.tan(angle/2))/2
                steps = max(3, math.ceil(abs(angle)*32))
                for j in range(1, steps):
                    a = angle*j/steps
                    points.append((cx+(x-cx)*math.cos(a)-(y-cy)*math.sin(a),
                                   cy+(x-cx)*math.sin(a)+(y-cy)*math.cos(a)))
            points.append((u,v))
        else:
            points.append(tuple(path[i:i+2]))
            i += 2
    return [(x*10,y*10) for x,y in points]


def add_ground_pours(board, objects, ground="GND"):
    """Expand one solid ground region per copper layer, in native mil units."""
    layers = {}
    for i,v in records(board,"POURED").items():
        pour = board["POUR",json.loads(i)[1]]
        layer = pour["layerId"]
        require(pour["netName"] == ground and not pour["keepIsland"], i)
        require(str(layer) not in layers, "Multiple ground regions on one layer")
        shapes = []
        for part in v["pourFill"]:
            rings = [curve(p) for p in part["path"]]
            if part["fill"]:
                g = Polygon(rings[0]).buffer(0)
                for hole in rings[1:]:
                    g = g.symmetric_difference(Polygon(hole).buffer(0))
            else:
                g = LineString(rings[0]).buffer(part["strokeWidth"]*5)
            shapes.append(g)
        fill = union_all(shapes)
        layers[str(layer)] = round(fill.area * MM**2, 3)
        for j,g in enumerate(getattr(fill,"geoms",[fill])):
            objects[f"fill:{layer}.{j}"] = ground,layer,g
    require(set(layers) == {"1","2"}, "Missing copper")
    return layers


def copper_graph(objects):
    keys = list(objects)
    tree = STRtree([objects[k][2] for k in keys])
    graph = defaultdict(set)
    for key,(n,l,g) in objects.items():
        if not n:
            continue
        for idx in tree.query(g,predicate="intersects"):
            other = keys[idx]
            m,q,h = objects[other]
            if other != key and n == m and (l == q or 12 in (l,q)):
                graph[key].add(other)

    return graph


def copper_review(path):
    board, _, pads, _ = physical(path)
    return trace_copper(board, pads, sha(path))


def trace_copper(board, pads, digest=None):
    """Check decoded copper, including isolated in-memory fault trials."""
    objects = dict(pads)
    angles, lengths, members = defaultdict(list), defaultdict(float), defaultdict(list)
    necks, right_angles = [], []
    for i, t in records(board, "LINE").items():
        net, layer, width = t["netName"], t["layerId"], t["width"]
        start, end = [(t[p+"X"], t[p+"Y"]) for p in ("start", "end")]
        line = LineString([start, end])
        objects["line:"+i] = (net, layer, line.buffer(width/2))
        lengths[net] += line.length*MM
        for (x,y),(u,v) in ((start,end),(end,start)):
            angles[net,layer,x,y].append((u-x,v-y,width))
        require(layer in {1,2} and width >= 8 and line.length > 0, i)
        if net in ("VBUS", "3V3", "GND"):
            require(width in (10,20), f"Power width {net} {i}: {width} mil")
            if width == 10:
                near = [k for k,(n,_,g) in pads.items() if k.startswith("U2.") and
                        n == net and g.distance(line) <= 64]
                require(near, "10 mil outside LQFP escape")
                necks.append(dict(id=i, net=net, layer=layer, endpoints=[list(start),list(end)], pins=near,
                                  length_mm=round(line.length*MM,4)))
    for node, legs in angles.items():
        for (a,b,w), (c,d,z) in combinations(legs,2):
            if a*c+b*d == 0:
                right_angles.append(node)
            if w != z:
                require(any(n == node[0] and g.covers(Point(*node[2:])) for n,_,g in pads.values()),
                        f"Unjustified width change {node}")
    require(not right_angles, f"90 degree corner {right_angles}")
    for i,v in records(board,"VIA").items():
        require((v["viaDiameter"],v["holeDiameter"]) == (24,12), i)
        pt = Point(v["centerX"],v["centerY"])
        require(all(pt.distance(g)>12 for _,_,g in pads.values()), "Via in pad")
        objects["via:"+i] = v["netName"],12,pt.buffer(12)
    for i,t in records(board,"TEARDROP").items():
        track = board["LINE", t["refs"][0]]
        require(track["netName"] == t["netName"] and track["layerId"] == t["layerId"], i)
        pts = [x for x in t["path"] if x != "L"]
        g = Polygon(zip(pts[::2],pts[1::2]))
        require(g.is_valid and g.area > 0 and objects["line:"+t["refs"][0]][2].intersects(g), i)
        objects["tear:"+i] = (t["netName"],t["layerId"],g)
    layers = add_ground_pours(board, objects)
    graph = copper_graph(objects)
    for key,(n,_,_) in pads.items():
        if n:
            members[n].append(key)

    def walk(start, target):
        queue = deque([[start]])
        seen = {start}
        while queue:
            chain = queue.popleft()
            if chain[-1] == target:
                return chain
            for other in sorted(graph[chain[-1]] - seen):
                seen.add(other)
                queue.append(chain+[other])
        raise ValueError(f"No physical path {start} to {target}")

    paths = {}
    for net, group in members.items():
        source = {"VBUS":"USB1.2","3V3":"U1.5","GND":"USB1.1"}.get(net,group[0])
        paths.update({target:walk(source,target) for target in group})
    loops = {}
    for pin,(cap,ground) in DECOUPLING.items():
        supply = walk(cap+".1",pin)
        require(not any(k.startswith("via:") for k in supply), pin)
        loops[pin] = dict(cap=cap, supply=supply, ground=walk(cap+".2",ground),
                          return_vias={k:sorted(x for i in graph[k] for x in graph[i]
                                               if i.startswith("line:") and x.startswith("via:"))
                                       for k in [cap+".2",ground]})
        require(all(loops[pin]["return_vias"].values()), f"Missing local return via {pin}")
        first, last = (loops[pin]["return_vias"][k][0] for k in (cap+".2",ground))
        shared = sorted(f for f in graph[first] & graph[last] if f.startswith("fill:2."))
        require(shared, f"No common ground plane for {pin}")
        loops[pin]["ground_via_pair"] = [first, shared[0], last]
    return dict(pcb_sha256=digest, paths=paths, loops=loops, gnd_mm2=layers,
                track_length_mm={n:round(x,3) for n,x in lengths.items()},
                neckdowns=necks, right_angles=right_angles,
                via_count=len(records(board,"VIA")), teardrops=len(records(board,"TEARDROP")))


def fabrication(path, archive):
    """Check the format and count exported objects for the Pulse one-click CAM profile."""
    import re
    import zipfile
    from hashlib import sha256
    board, _, pads, _ = physical(path)
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None and len(z.namelist()) == len(set(z.namelist())), "Invalid CAM ZIP")
        files = {f:z.read(f) for f in z.namelist()}
    layers = {}
    for ext in "GTL GBL GTS GBS GTO GTP GKO".split():
        name, = [f for f in files if f.endswith("."+ext)]
        text = files[name].decode("ascii")
        require("%FSLAX45Y45*%" in text and "%MOMM*%" in text and text.rstrip().endswith("M02*"), ext)
        layers[ext] = text
    outline = [(int(x),int(y)) for x,y in re.findall(r"X(\d+)Y(\d+)D0[12]", layers["GKO"])]
    require(len(outline)==5 and outline[0]==outline[-1] and set(outline)==
            {(x,y) for x in (254000,5842000) for y in (254000,4826000)}, "Wrong outline")
    drills = {}
    for kind in ("PTH_Through","NPTH_Through","PTH_Through_Via"):
        t = files[f"Drill_{kind}.DRL"].decode("ascii")
        require("METRIC" in t and t.rstrip().endswith("M30"), kind)
        drills[kind] = sum(s.startswith("X") for s in t.splitlines())
        if kind == "PTH_Through":
            require(t.count("G85")==4, "USB shell slots")
        if kind == "NPTH_Through":
            require("T01C3.20000" in t, "Mounting hole diameter")
    require(drills == {"PTH_Through":64,"NPTH_Through":4,"PTH_Through_Via":48}, "Drill counts")
    drops = sum(t.split("G04 TearDrop Start*")[1].split("G04 TearDrop End*")[0].count("G36*")
                for t in (layers["GTL"],layers["GBL"]))
    require(drops == len(records(board,"TEARDROP")) > 0, "CAM teardrop count")
    silks = [v for v in records(board,"ATTR").values() if v.get("valueVisible") and v["layerId"]==3]
    silks.extend(records(board,"STRING").values())
    require(len(silks)==58 and all(v["fontFamily"]=="Arial" and v["fontSize"]>=34 for v in silks), "Silkscreen")
    glyphs = []
    block = layers["GTO"].split("G04 Text Start*")[1].split("G04 Text End*")[0]
    for region in re.findall(r"G36\*(.*?)G37\*",block,re.S):
        coords = [(int(x)/2540,int(y)/2540) for x,y in re.findall(r"X(\d+)Y(\d+)D0[12]",region)]
        require(len(coords)>=3, "Incomplete text region")
        glyphs.append(Polygon(coords).buffer(0))
    require(len(glyphs)>len(silks), "Missing exported text")
    ink = union_all(glyphs)
    obstacles = [g.buffer(2) for _,_,g in pads.values()]
    obstacles += [Point(v["centerX"],v["centerY"]).buffer(12) for v in records(board,"VIA").values()]
    obstacles += [Point(v["centerX"],v["centerY"]).buffer(65) for v in records(board,"PAD").values()]
    gap = min(ink.distance(g) for g in obstacles)
    require(gap>0 and box(110,110,2290,1890).contains(ink), f"Text touches mask opening or edge {gap}")
    return dict(pcb_sha256=sha(path),zip_sha256=sha(archive),board_mm=[55.88,45.72],drills=drills,
                teardrops=drops,text_regions=len(glyphs),text_to_opening_mm=round(gap*MM,4),
                text_objects=len(silks),hashes={f:sha256(x).hexdigest() for f,x in files.items()})
