"""Independent Pulse revision and manufacturing constraints. Read only."""
from pathlib import Path
import csv
import io
import re
from zipfile import ZipFile

from contest_pins import attrs, native, records, load, sha, require, pad_nets
from land_patterns import inspect as land_inspect

R1 = Path(__file__).resolve().parents[1]/"examples/F_Pulse"
TARGETS = {"USB1", "LED1", "SW1", "SW2"}


def patterns(pcb):
    return land_inspect(pcb, required=TARGETS)


def purchase_list(pcb):
    _,board,footprints=native(pcb,"PCB","FOOTPRINT")
    _,_,devices=native(pcb,"PCB","DEVICE")
    refs,ids,fps=attrs(board,"Designator"),attrs(board,"Device"),attrs(board,"Footprint")
    result=io.StringIO()
    writer=csv.writer(result,lineterminator="\n")
    writer.writerow(["Designator","Qty","Manufacturer","Manufacturer Part","LCSC","Footprint","Library"])
    for ident,ref in sorted(refs.items(), key=lambda item:item[1]):
        d=devices[ids[ident]]["META","META"]["attributes"]
        code=d["LCSC Purchase Code" if ref in TARGETS else "Supplier Part"]
        require(re.fullmatch("C[0-9]+",code), f"Invalid purchase code {ref}")
        fp=footprints[fps[ident]]["META","META"]["title"]
        writer.writerow([ref,1,d["Manufacturer"],d["Manufacturer Part"],code,fp,
                         "Project custom" if ref in TARGETS else "Original"])
    return result.getvalue()


def check_cam(archive):
    with ZipFile(archive) as z:
        drill=z.read("Drill_PTH_Through.DRL").decode("ascii")
        silk=z.read(next(x for x in z.namelist() if x.endswith(".GTO"))).decode("ascii")
    require("METRIC" in drill and "T02C0.50000" in drill,"Wrong USB slot cutter")
    section=drill.split("\nT02",2)[-1].split("\nT03")[0]
    slots=re.findall(r"X([\d.]+)Y([\d.]+)G85X([\d.]+)Y([\d.]+)",section)
    centres=set()
    for slot in slots:
        x,y,u,v=map(float,slot)
        require(abs(x-u)<.001 and abs(abs(y-v)-.7)<.001,"USB slot direction or length")
        centres.add((round(x,4),round((y+v)/2,4)))
    require(centres=={(x,y) for x in (10.666,19.306) for y in (4.4016,8.2016)} and len(slots)==4,
            "USB drill datum mismatch")
    require("%FSLAX45Y45*%" in silk and "%MOMM*%" in silk,"Unexpected CAM units")
    points=re.findall(r"X(-?\d+)Y(-?\d+)D0[123]",silk)
    require(points and all(100<int(x)/2540<2300 and 100<int(y)/2540<1900 for x,y in points),
            "Silk endpoints outside board")


def placements(board):
    refs=attrs(board,"Designator")
    return {refs[k]:tuple(v[field] for field in ("x","y","angle","layerId","locked"))
            for k,v in records(board,"COMPONENT").items()}


def check_revision(folder,pcb,schematic,stage):
    original=R1/"BoardCraft_F_Pulse"
    old=original/"pcb/PCB1.epcb2"
    sch=original/"sch/Main/P1.esch2"
    uid,board,fp=native(pcb,"PCB","FOOTPRINT")
    old_uid,baseline,_=native(old,"PCB")
    page_id,page,schem_fp=native(schematic,"SCH_PAGE","FOOTPRINT")
    old_page_id,old_page,_=native(sch,"SCH_PAGE")
    require(uid!=old_uid and page_id!=old_page_id,"R2 must use independent document IDs")
    require(placements(board)==placements(baseline),"Placement or locks changed")
    for kind in ("POLY","PAD"):
        require(records(board,kind)==records(baseline,kind),f"Changed mechanical {kind}")
    require(pad_nets(board)==pad_nets(baseline) and load(folder/"bom.json")==load(R1/"bom.json"),
            "Pin map or material change")
    for kind in ("COMPONENT","WIRE","LINE"):
        require(records(page,kind)==records(old_page,kind),"Schematic topology changed")
    report=patterns(pcb)
    require(report["status"]=="matched" and set(report["checked"])==TARGETS and report["pads"]==24,
            f"R2 drawing mismatch: {report['blocked']}")
    for ref,model in report["checked"].items():
        key=model["footprint"]
        require(fp[key]==schem_fp[key] and fp[key]["META","META"]["title"].startswith("BC_R2_"),
                f"Different embedded pattern {ref}")
    if stage=="final":
        ev=folder/"evidence"
        require(report==load(ev/"patterns.json"),"Stale drawing comparison")
        result=load(ev/"after-pour.json")
        pour=ev/"after-pour.epcb2"
        require(sha(pour)==result["pcb_sha256"] and not result["rat"]["hasMore"] and
                result["rat"]["total"]==len(result["rat"]["items"]) and
                {v["net"] for v in result["rat"]["items"]}=={"GND"},"Invalid intermediate ground evidence")
        _,initial,_=native(pour,"PCB")
        require(records(initial,"POURED") and all(v["netName"]!="GND"
                for kind in ("LINE","VIA") for v in records(initial,kind).values()),
                "Unexpected early ground routing")
        for kind in ("LINE","VIA"):
            require(records(initial,kind)=={k:v for k,v in records(board,kind).items() if v["netName"]!="GND"},
                    "Non-ground routing changed after pour")
        check_cam(folder/"Pulse_R2_Review.zip")
        require((folder/"purchase.csv").read_text(encoding="utf-8-sig")==purchase_list(pcb),
                "Stale purchase list")
