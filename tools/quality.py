"""Read-only PCB quality assessment for single-board JLCEDA Pro projects."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import hashlib
import json
import math
import re

from shapely import Point, Polygon, box

import electrical as e
import ground_sheet
from contest_pins import attrs, load, records, require, sha
from pulse_geometry import MM, physical_pads

ROOT=e.ROOT
DATA=ROOT/"evidence/quality.json"
VIEW=ROOT/"review/quality.html"
TEMPLATE=ROOT/"tools/quality-view.html"
CLI=ROOT/"evidence/quality-cli.json"
GATE=ROOT/"evidence/quality-gate.json"

# A pending check contributes neither awarded nor evaluated weight. Only a
# documented absence can remove a check from the applicable denominator.
GROUPS={"连接":20,"布局":15,"供电":20,"信号":15,"布线":10,"制造":10,"丝印":5,"追溯":5}
CHECKS={
    "pins":("连接",5,"原理图与 PCB 逐脚、UID","检查网表和器件身份",True),
    "drc":("连接",7,"原理图及 PCB 错误","先定位原生 DRC 错误",True),
    "rat":("连接",5,"未连接飞线","重铺后检查每个未连接端点",True),
    "warn":("连接",3,"原理图警告清零","核对悬空引脚和供应商属性",False),
    "inside":("布局",4,"器件焊盘在板内","确认板框及板边特殊工艺",True),
    "clear":("布局",6,"全器件装配空间","检查本体、螺钉、插合和焊接工具净空",False),
    "lock":("布局",3,"机械基准复核","核对接口、外形和锁定孔位",False),
    "layers":("布局",2,"层数决策记录","保留最低可行层数的试布依据",False),
    "width":("供电",5,"电源及地线至少 10 mil","从真实节点重新引线，优先 20 mil",True),
    "bypass":("供电",4,"高频旁路正端直达与容值","核对共享电容和未直达的电源脚",False),
    "return":("供电",3,"旁路两端独立接地孔","核对同片地铜与芯片回地脚",False),
    "rating":("供电",3,"已知稳压输出上的电容耐压","补齐额定值并核对电源上限",True),
    "domain":("供电",2,"已建模电源和地未直接同网","核对电源脚、地脚及稳压器输入输出",True),
    "budget":("供电",3,"工况、热与有效容量","核对并发负载、偏压、温升和完整回流",False),
    "crystal":("信号",5,"无源晶体同层无过孔","检查晶体脚名、同层走线与负载",False),
    "diff":("信号",5,"差分阻抗与参考面","补齐接口拓扑、阻抗和连续回流证据",False),
    "emc":("信号",5,"信号及 EMC 设计复核","检查时钟、敏感节点与噪声源",False),
    "bend":("布线",3,"直线方向符合 45° 网格","复核非标准角度或特殊几何",False),
    "inactive":("布线",2,"停用铜层无残留线段","启用层前复核遗留对象",False),
    "segment":("布线",3,"供电段同宽与降宽依据","核对拐角和过渡点，排除无节点变宽",False),
    "drop":("布线",2,"泪滴、重铺与复验记录","核对首次完整 DRC 和后续重铺记录",False),
    "pads":("制造",4,"独立焊盘无相接","独立焊盘分离后用铜线连接",True),
    "via":("制造",2,"过孔孔口避开焊盘","盘中孔需独立核对填孔盖孔工艺",False),
    "fab":("制造",4,"封装与制造验收","核对厂家图纸、钢网、CAM 和工艺",False),
    "arial":("丝印",2,"可见文字使用 Arial","核对可见位号或注释字体",False),
    "visible":("丝印",2,"器件位号可见","检查隐藏位号和装配图例外",False),
    "read":("丝印",1,"成图文字避让复核","核查 1:1 成图、开窗及接口功能标注",False),
    "entry":("追溯",2,"规则入口及全网分类","复核门禁、清单与修订摘要",False),
    "stage":("追溯",3,"独立布局与终检证据","补齐各阶段时间、实物对象和检查依据",False),
}


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,
                                     allow_nan=False,separators=(",",":")).encode()).hexdigest()


def summarize(rows):
    require(set(rows)==set(CHECKS),"Incomplete rubric")
    groups={g:dict(earned=0,assessed=0,applicable=0,total=0) for g in GROUPS}
    veto=[]
    for key,(g,w,_,_,critical) in CHECKS.items():
        status=rows[key]["status"]
        require(status in ("pass","fail","pending","na"),"Unknown verdict")
        require(status!="na" or key in ("crystal","diff","bypass","return","rating"),"Invalid exclusion")
        group=groups[g]
        group["total"]+=w
        if status!="na":
            group["applicable"]+=w
        if status in ("pass","fail"):
            group["assessed"]+=w
        if status=="pass":
            group["earned"]+=w
        if critical and status=="fail":
            veto.append(key)
    require({g:r["total"] for g,r in groups.items()}==GROUPS and sum(GROUPS.values())==100,"Weights")
    a,b,c=[sum(g[k] for g in groups.values()) for k in ("earned","assessed","applicable")]
    return dict(groups=groups,earned=a,assessed=b,applicable=c,coverage=round(100*b/c,1),
                veto=veto,score=None if veto or not b else round(100*a/b,1),
                bounds=None if veto or not b else [round(100*a/c,1),round(100*(a+c-b)/c,1)])


def outline(board):
    rings=[r["path"] for r in records(board,"POLY").values() if r["layerId"]==11]
    if len(rings)!=1:
        return None
    p=rings[0]
    if p[0]=="R" and len(p)==7 and p[-2:]==[0,0]:
        _,x,y,w,h,_,_=p
        return box(x,y-h,x+w,y) if min(w,h)>0 else None
    coords=[a for a in p if a!="L"]
    if (len(coords)<8 or len(coords)%2 or coords[:2]!=coords[-2:] or
            not all(isinstance(x,(float,int)) for x in coords)):
        return None
    ring=Polygon(zip(coords[::2],coords[1::2]))
    return ring if ring.is_valid and ring.area>0 else None


def signature(s):
    b=s["board"]
    def items(k):
        return sorted(records(b,k).values(),key=digest)
    shapes={}
    for i,name in attrs(b,"Designator").items():
        fp=s["footprints"][attrs(b,"Footprint")[i]]
        shapes[name]=sorted(records(fp,"PAD").values(),key=digest)
    # Do not compare scores across different pads, rule assignments or hardware.
    return {k:digest(v) for k,v in {
        "布线策略版本":[GROUPS,CHECKS,sha(e.LIB)],
        "网表及引脚":[s["nets"],s["names"]],"器件与封装":[s["parts"],shapes],
        "板框及安装孔":[[r for r in items("POLY") if r["layerId"]==11],items("PAD")],
        "叠层":[s["layers"],records(b,"LAYER_PHYS")],
        "原生规则":[records(b,k) for k in ("RULE","RULE_SELECTOR","RULE_TEMPLATE")],
        "锁定器件":{ref:[b["COMPONENT",i].get(k) for k in ("x","y","angle","layerId")]
                  for i,ref in attrs(b,"Designator").items() if b["COMPONENT",i]["locked"]},
    }.items()}


def compare(a,b):
    reasons=[k for k in sorted(set(a["basis"])|set(b["basis"]))
             if a["basis"].get(k)!=b["basis"].get(k)]
    if a["summary"]["veto"] or b["summary"]["veto"]:
        reasons.append("存在否决项")
    if not a["cli"] or not b["cli"] or a["cli"]["tool"]!=b["cli"]["tool"]:
        reasons.append("专业版证据不一致")
    def mask(d):
        return {k for k,v in d["checks"].items() if v["status"] in ("pass","fail")}
    if mask(a)!=mask(b) or any((a["checks"][k]["status"]=="na")!=(b["checks"][k]["status"]=="na") for k in CHECKS):
        reasons.append("证据或适用范围不同")
    if not a["basis"].get("制造验收依据") or not b["basis"].get("制造验收依据"):
        reasons.append("制造条件未确认")
    if not a["summary"]["assessed"] or not b["summary"]["assessed"]:
        reasons.append("没有可比证据")
    return dict(reasons=reasons,delta=None if reasons else round(b["summary"]["score"]-a["summary"]["score"],1))


def segment_changes(lines,pads,vias):
    """Only unambiguous two-edge bends are tested. T junctions are real nodes."""
    ends=defaultdict(list)
    for key,t in lines.items():
        for end in ("start","end"):
            ends[t["netName"],t["layerId"],t[end+"X"],t[end+"Y"]].append(key)
    result=[]
    for (net,layer,x,y),ids in ends.items():
        if len(ids)!=2 or len({lines[k]["width"] for k in ids})==1:
            continue
        pt=Point(x,y)
        if any(n==net and l in (12,layer) and g.covers(pt) for n,l,g in pads.values()):
            continue
        if any(v["netName"]==net and pt.distance(Point(v["centerX"],v["centerY"]))<=v["viaDiameter"]/2 for v in vias):
            continue
        if any(k not in ids and t["netName"]==net and t["layerId"]==layer and
               e_line(t).distance(pt)<1e-5 for k,t in lines.items()):
            continue
        result.append([net,x,y,*ids])
    return result


def e_line(t):
    from shapely import LineString
    return LineString([(t[x+"X"],t[x+"Y"]) for x in ("start","end")])


def voltage_screen(s,report,models):
    unknown,bad,checked=[],[],[]
    for reg in report["regulators"]:
        if not reg["cases"]:
            unknown.append(reg["ref"])
            continue
        ref=reg["ref"]
        model=models[s["parts"][ref]["Manufacturer Part"]]
        for r,part in report["components"].items():
            if part["role"]!="rail_capacitor" or reg["vout"] not in (s["nets"].get(r+".1"),s["nets"].get(r+".2")):
                continue
            value=s["parts"][r]["Voltage Rating"]
            match=re.fullmatch(r"([0-9]+(?:[.][0-9]+)?)\s*V",value.strip())
            if not match or float(match[1])<=0:
                unknown.append(r)
            elif float(match[1])<model["nominal_v"]:
                bad.append(r+" "+value+" < "+str(model["nominal_v"])+" V")
            else:
                checked.append(r)
    return bad,unknown,checked


def draw_data(ring,lines,pads,vias,rails):
    if ring is None or not pads:
        return None
    def xy(x,y):
        return [round(x,3),round(-y,3)]
    return dict(edge=[xy(x,y) for x,y in ring.exterior.coords],
                lines=[[*xy(t["startX"],t["startY"]),*xy(t["endX"],t["endY"]),t["width"],
                        t["layerId"],t["netName"]] for t in lines.values()],
                pads=[[p,n,[xy(x,y) for x,y in g.exterior.coords]] for p,(n,_,g) in pads.items()],
                vias=[[*xy(v["centerX"],v["centerY"]),v["viaDiameter"],v["netName"]] for v in vias],
                rails=sorted(rails))


def assess(s,report,inv=None,stage=None,gate=False,assembly=None,mesh=None,external_holds=None):
    b=s["board"]
    rows={}
    def add(key,value,detail):
        require(key not in rows,"Repeated check")
        state={True:"pass",False:"fail",None:"pending","na":"na"}[value]
        rows[key]=dict(status=state,detail=detail)
    def certified(*names):
        if not stage:
            return None
        states=[stage["checks"].get(k,{}).get("status") for k in names]
        if "fail" in states:
            return False
        return True if set(states)=={"pass"} else None
    live=report["cli"]
    if live:
        add("pins",True,f'{len(s["nets"])} 个逻辑脚，UID 与两端网表一致')
        add("drc",not (live["errors"] or live["pcb"]),f'原理图错误 {live["errors"]}，PCB 报错组 {live["pcb"]}')
        add("rat",live["rat"]==0,f'{live["rat"]} 条飞线')
        add("warn",not live["warnings"],f'{len(live["warnings"])} 条 '+", ".join(sorted(set(live["warnings"]))))
    else:
        for k in ("pins","drc","rat","warn"):
            add(k,None,"没有同版专业版读回")
    ring=outline(b)
    pads={}
    try:
        if s["layers"]==[1,2]:
            pads=physical_pads(b,s["footprints"])
    except (ValueError,TypeError,NotImplementedError,KeyError,IndexError):
        pass
    vias=list(records(b,"VIA").values())
    stats=dict(parts=len(s["parts"]),pins=len(s["nets"]),nets=len(report["nets"]),vias=len(vias))
    if pads:
        if ring is not None:
            bad=[p for p,(_,_,g) in pads.items() if not ring.contains(g) or g.intersects(ring.boundary)]
            gap,p=min((g.distance(ring.boundary)*MM,p) for p,(_,_,g) in pads.items())
            stats["edge_mm"]=round(gap,4)
            add("inside",not bad,", ".join(bad) or f"最近 {p}，距板边 {gap:.3f} mm")
        pairs=[(g.distance(h)*MM,p,q) for (p,(_,l,g)),(q,(_,m,h)) in combinations(pads.items(),2)
               if l==m or 12 in (l,m)]
        if pairs:
            gap,p,q=min(pairs)
            stats["gap_mm"]=round(gap,4)
            add("pads",gap>1e-8,f"{p} / {q} 最小净距 {gap:.4f} mm")
        hits=sorted({p for v in vias for p,(_,_,g) in pads.items()
                     if g.distance(Point(v["centerX"],v["centerY"]))<=v["holeDiameter"]/2})
        add("via",None if hits else True,", ".join(hits) or f"{len(vias)} 个过孔孔口未触及器件焊盘")
    for key in ("inside","pads","via"):
        if key not in rows:
            add(key,None,"缺少支持的外形或焊盘几何")
    if assembly:
        gap,ref,other=min((r["tool_gap_mm"],p,r["neighbor"]) for p,r in assembly.items())
        stats["assembly_mm"]=gap
        add("clear",gap>0 and certified("PCB-V04"),f"{len(assembly)} 个装配对象，{ref} / {other} 最小包络净距 {gap} mm")
    else:
        add("clear",None,"缺少全板本体及工具包络")
    for key,code in (("lock","PCB-P11"),("layers","PCB-P12"),("drop","PCB-V06"),("read","PCB-V02")):
        val=certified(code)
        add(key,val,code+" "+(stage["checks"].get(code,{}).get("rationale","终检待核") if stage else "终检待核"))
    rails={n["name"] for n in inv["nets"] if n["class"] in ("power","ground")} if inv else set(report["rails"])|{report["ground"]}-{""}
    lines={k:v for k,v in records(b,"LINE").items() if v["layerId"] in s["layers"]}
    power={k:t for k,t in lines.items() if t["netName"] in rails}
    supported=s["layers"]==[1,2] and not any(records(b,k) for k in ("ARC","CARC","FILL","REGION","SOLIDREGION"))
    narrow=[k for k,t in power.items() if t["width"]<10-1e-6]
    stats["widths"]={str(w):n for w,n in sorted(Counter(t["width"] for t in power.values()).items())}
    stats["narrow_ids"]=narrow
    add("width",False if narrow else True if inv and power and supported else None,
        f"已识别 {len(power)} 段，低于 10 mil 共 {len(narrow)} 段"+("，电源域未完整分类" if not inv else ""))
    cap=report["bypass"]
    for key,tags in (("bypass",{"NO_CAP","SHARED","AMBIGUOUS","NO_DIRECT_COPPER","VALUE_REVIEW"}),
                     ("return",{"NO_CAP","RETURN_UNPROVEN","AMBIGUOUS"})):
        bad=[v["pin"]+" → "+v.get("candidate","—") for v in cap if tags.intersection(v["issues"])]
        value=not bad if cap else "na" if inv and len(s["parts"]) and not any(
            n.startswith(("VDD","VCC","VBAT")) for n in s["names"].values()) and not report["regulators"] else None
        add(key,value,", ".join(bad) or (f"{len(cap)} 个已建模端点" if cap else "没有已识别的对应电源脚"))
    bad,unknown,checked=voltage_screen(s,report,load(e.LIB)["devices"])
    add("rating",False if bad else None if unknown or not checked else True,
        ", ".join(bad+unknown) or f"{len(checked)} 颗电容已比标称输出，输入与裕量另核")
    ports=[]
    for ref,model in e.recognize(s,load(e.LIB),[]).items():
        pairs=[(num,g) for num,g,_ in model.get("bypass",[])]
        if model["kind"]=="ldo":
            pairs=list(combinations([model["vin"],model["vout"],*model["grounds"]],2))
        ports.extend((ref+"."+str(p),ref+"."+str(q)) for p,q in pairs)
    joined=[p+" = "+q for p,q in ports if s["nets"][p] and s["nets"][p]==s["nets"][q]]
    missing=any(not s["nets"][p] or not s["nets"][q] for p,q in ports)
    add("domain",False if joined else None if not ports or missing else True,
        ", ".join(joined) or f"模型覆盖 {len(ports)} 组端点，仅检查直接同网")
    add("budget",None,"未取得完整负载、温升、容差和偏压下限")
    def absent(name):
        return inv and inv["features"][name]["state"]=="absent"
    crystals={n["name"] for n in inv["nets"] if n["class"]=="crystal"} if inv else set()
    clocks=[v for v in report["clocks"] if v["state"]!="unconnected"]
    cv=[v for v in vias if v["netName"] in crystals]
    cl=[t for t in lines.values() if t["netName"] in crystals]
    if absent("crystal") and not crystals and not clocks:
        add("crystal","na","清单确认无外接无源晶体")
    else:
        known={n for v in clocks if v["state"]=="nominal" for n in v["nets"]}
        valid=bool(known) and known==crystals=={t["netName"] for t in cl} and supported and bool(pads)
        add("crystal",not cv and all(t["layerId"]==1 for t in cl) if valid else None,
            f"已分类 {len(crystals)} 网，{len(cv)} 个过孔，起振另验" if valid else "模型或网络分类不完整")
    diff=[n["name"] for n in inv["nets"] if n["class"]=="differential"] if inv else []
    add("diff","na" if absent("differential") and not diff else None,
        "、".join(diff) or ("清单确认无差分" if absent("differential") else "无接口清单"))
    add("emc",certified("SI","EMC"),"依据同版 SI 和 EMC 设计终检，未计实测")
    disabled=[d for code,d in report["issues"] if code=="INACTIVE_TRACKS"]
    add("inactive",not disabled,", ".join(disabled) or "停用铜层无直线")
    odd=[]
    for k,t in lines.items():
        x,y=(abs(t["end"+a]-t["start"+a]) for a in ("X","Y"))
        if min(x,y,abs(x-y))>0.01:
            odd.append(k)
    stats["line_mm"]=round(sum(e_line(t).length for t in lines.values())*MM,3)
    stats["lines"]=len(lines)
    stats["odd_ids"]=odd
    add("bend",not odd if supported and lines else None,f"{len(lines)} 段直线，偏离轴向或 45° 共 {len(odd)} 段")
    changes=segment_changes(power,pads,vias) if supported and pads else []
    stats["changes"]=changes
    local=any(t["width"]<20 for t in power.values())
    notes=certified("PCB-R11/R12") if local else True
    add("segment",False if changes else notes if inv and supported and power and pads else None,
        f"发现 {len(changes)} 处非节点变宽。"+("降宽依据待核" if local and not notes else
        "降宽有终检记录" if local else "未发现受限降宽"))
    attrs_b=records(b,"ATTR").values()
    texts=[v for v in attrs_b if v["layerId"] in (3,4) and (v.get("valueVisible") or v.get("keyVisible"))]
    texts.extend(v for v in records(b,"STRING").values() if v["layerId"] in (3,4))
    arial=sum(t.get("fontFamily")=="Arial" for t in texts)
    refs={v["value"] for v in texts if v.get("key")=="Designator" and v["valueVisible"]}
    add("arial",arial==len(texts) if texts else None,f"板级文字 {arial} / {len(texts)} 使用 Arial")
    add("visible",refs==set(s["parts"]),f"{len(refs)} / {len(s['parts'])} 个位号可见")
    add("fab",None if external_holds else certified("FAB"),"、".join(external_holds or []) or "制造与封装验收待核")
    add("entry",True if gate and inv else None,"规则入口与全网分类已绑定" if gate and inv else "缺少完整工程清单")
    add("stage",True if assembly and stage and gate else None,"布局与终检已复算" if assembly and stage and gate else "独立阶段证据不足")
    return dict(project=s["project"],sources=s["files"],cli=live,stats=stats,checks=rows,
                summary=summarize(rows),basis=signature(s),mesh=mesh,scene=draw_data(ring,lines,pads,vias,rails),
                issues=report["issues"],holds=external_holds or [],production_release=False)


def convergence(s,report,db,cam,raw):
    live=e.verify_cli(s,cam)
    require(not any(live[k] for k in ("errors","pcb","rat")) and
            hashlib.sha256(raw).hexdigest()==cam["gbl_sha256"],"Unbound Gerber")
    result=ground_sheet.estimate(s["board"],report,db["assumptions"],
                                 physical_pads(s["board"],s["footprints"]),raw,shifted=True)
    result.update(utc=live["utc"],gbl_sha256=cam["gbl_sha256"])
    return result


def bind_stage(s,inv,stage,gate):
    pcb=next(v for k,v in s["files"].items() if k.endswith(".epcb2"))
    schematic=next(v for k,v in s["files"].items() if k.endswith(".esch2"))
    require(gate["exit_code"]==0 and gate["pcbs"][s["project"]]==pcb,"Rule entry drift")
    require(pcb==stage["artifacts"]["pcb"]["sha256"]==inv["source_sha256"]
            and stage["stage"]=="final" and s["project"]==stage["project"]==inv["project"]
            and schematic==inv["schematic_sha256"] and stage["revision"]==inv["revision"]
            and len(s["layers"])==inv["layers"] and e.connected(s["nets"])==e.inventory_pins(inv)
            and s["parts"].keys()=={part["ref"] for part in inv["components"]},"Stale stage or inventory")


def experiment():
    import transfer
    # Reuse the signed-off trial sequence. Only its two measured predicates
    # can be replayed, not an invented full geometry for the transient states.
    rows=[]
    for case in transfer.build()["cases"].values():
        steps=[]
        for t in case["steps"]:
            checks={k:dict(status="pending") for k in CHECKS}
            checks["width"]["status"]="fail" if t["width"]<10 else "pass"
            checks["drc"]["status"]="fail" if t["errors"] else "pass"
            steps.append(dict(width=t["width"],count=t["count"],errors=t["errors"],
                              veto=summarize(checks)["veto"]))
        rows.append(dict(project=case["project"],net=case["rail"],steps=steps))
    return rows


def build(boards,trials=None,sources=None):
    require(boards and len({b["project"] for b in boards})==len(boards),"Missing or duplicate projects")
    pairs={str(i)+"/"+str(j):compare(a,b) for i,a in enumerate(boards) for j,b in enumerate(boards) if i!=j}
    return dict(schema=1,checks=CHECKS,groups=GROUPS,boards=boards,trials=trials or [],pairs=pairs,
                sources=sources or {},production_release=False)


def suite():
    import contest_audit, project_gate, pulse_preflight
    from package_pulse import native_files
    cli=load(CLI)["projects"]
    gate=load(GATE)
    db=load(e.LIB)
    sources=[CLI,GATE,e.LIB,ROOT/"evidence/transfer-width.json"]
    boards=[]
    for f,_ in native_files():
        if f.suffix!=".eprj3":
            continue
        s=e.snapshot(f)
        ev=f.parent.parent/"evidence"
        inv=load(ev/"inventory.json")
        stage=load(ev/"stage-final.json")
        bind_stage(s,inv,stage,gate)
        sources.extend([ev/"inventory.json",ev/"stage-final.json"])
        plans=[contest_audit.select(inv,phase) for phase in ("schematic","final")]
        require(not any(p["unresolved"] for p in plans),"Missing classification")
        report=e.analyze(s,db,cli[f.stem])
        holds=[]
        assembly=mesh=None
        if (ev/"preflight.json").is_file():
            require(project_gate.run(ev.parent,True)["status"]=="ok","Stage validation failed")
            assembly=load(ev/"geometry.json")["component_measurements"]
            holds=[item["title"] for item in pulse_preflight.verify(ev.parent)["issues"]]
            sources.extend([ev/"preflight.json",ev/"geometry.json",ev/"stage-layout.json"])
        if report["paths"]:
            folder=DATA.parent/"electrical-planes"
            cam=folder/(f.stem+".json")
            gbl=folder/(f.stem+".GBL")
            sources.extend([cam,gbl])
            mesh=convergence(s,report,db,load(cam),gbl.read_bytes())
        board=assess(s,report,inv,stage,True,assembly,mesh,holds)
        board["modules"]=[sorted(p["modules"]) for p in plans]
        board["basis"]["规则分类"]=digest([board["modules"],{n["name"]:n["class"] for n in inv["nets"]}])
        board["basis"]["制造验收依据"]=digest([stage["checks"].get("FAB"),holds]) if assembly else None
        boards.append(board)
    require(len(boards)==len(cli)==5,"Incomplete quality suite")
    return build(boards,experiment(),{p.relative_to(ROOT).as_posix():hashlib.sha256(
        p.read_bytes().replace(b"\r\n",b"\n") if p.name=="transfer-width.json" else p.read_bytes()
    ).hexdigest() for p in sources})


def render(data):
    payload=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    return TEMPLATE.read_text("utf8").replace("@@QUALITY@@",payload.replace("<","\\u003c"))


def encode(data):
    text=json.dumps(data,ensure_ascii=False,allow_nan=False,indent=1)
    # Keep numeric XY pairs on one line so that evidence diffs remain readable.
    return re.sub(r"\[\n +(-?[0-9.]+),\n +(-?[0-9.]+)\n +\]",r"[\1, \2]",text)+"\n"


def verify(data):
    require(encode(data)==DATA.read_text("utf8"),"Stale quality evidence")
    require(render(data)==VIEW.read_text("utf8"),"Stale quality page")


def single(project,out,live=False,plane=False,other=None,process=None):
    require(not out.exists(),"Use a new directory")
    require(not plane or live,"--plane needs --live")
    sources=[e.snapshot(p) for p in ([project,other] if other else [project])]
    require(all(not out.resolve().is_relative_to(s["root"]) for s in sources),"Output inside project")
    require(len({s["root"] for s in sources})==len(sources),"Select distinct inputs")
    boards,files=[],{}
    for i,s in enumerate(sources):
        board,record,raw=analyze_project(s,live,plane)
        if other:
            board["project"]=("A · " if i==0 else "B · ")+board["project"]
        board["basis"]["制造验收依据"]=process
        boards.append(board)
        prefix=("A-" if i==0 else "B-") if other else ""
        if record:
            files[prefix+"cli.json"]=encode(record).encode()
        if raw:
            files[prefix+"Gerber_BottomLayer.GBL"]=raw
    data=build(boards)
    require(all(sha(s["root"]/p)==h for s in sources for p,h in s["files"].items()),"Source changed during analysis")
    files.update({"index.html":render(data).encode(),"quality.json":encode(data).encode()})
    out.mkdir(parents=True)
    for filename,body in files.items():
        with (out/filename).open("xb") as stream:
            stream.write(body)
    return data


def analyze_project(s,live,plane):
    record,raw=e.sample(s,plane) if live else (None,None)
    db=load(e.LIB)
    report=e.analyze(s,db,record)
    mesh=None
    if raw and report["paths"] and not any(report["cli"][k] for k in ("errors","pcb","rat")):
        mesh=convergence(s,report,db,record,raw)
    return assess(s,report,mesh=mesh),record,raw


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path,nargs="?")
    parser.add_argument("--out",type=Path)
    parser.add_argument("--compare",type=Path,help="Second editable project")
    parser.add_argument("--process",type=Path,help="Shared manufacturing specification for both boards")
    parser.add_argument("--live",action="store_true")
    parser.add_argument("--plane",action="store_true")
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--check",action="store_true")
    group.add_argument("--refresh-suite",action="store_true")
    args=parser.parse_args()
    if args.check or args.refresh_suite:
        require(not any((args.project,args.out,args.live,args.plane,args.compare,args.process)),"Use a single mode")
        data=suite()
        if args.refresh_suite:
            DATA.write_text(encode(data),"utf8",newline="\n")
            VIEW.write_text(render(data),"utf8",newline="\n")
        verify(data)
    else:
        require(args.project and args.out,"Specify PROJECT --out NEW_DIR or --check")
        require(not args.process or (args.compare and args.process.is_file() and
                args.process.read_bytes().strip()),"Provide a nonempty shared process specification with --compare")
        data=single(args.project,args.out,args.live,args.plane,args.compare,
                    sha(args.process) if args.process else None)
    veto=False
    for b in data["boards"]:
        r=b["summary"]
        veto|=bool(r["veto"])
        print(b["project"],"verified points",r["earned"],"/",r["assessed"],"coverage",r["coverage"],
              "veto",r["veto"],"production HOLD")
    return 2 if veto else 0


if __name__=="__main__":
    try:
        raise SystemExit(main())
    except (ValueError,KeyError,IndexError,TypeError,OSError) as exc:
        raise SystemExit("Quality review blocked: "+str(exc))
