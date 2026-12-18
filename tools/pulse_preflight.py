"""Reproduce the Pulse R1 or R2 drawing comparison without opening the EDA or downloading PDFs."""
import argparse
import json
from pathlib import Path
import sys
from contest_audit import ROOT, INPUT_ERRORS
from contest_pins import attrs, load, native, records, require, sha

FOLDER = ROOT/"examples/F_Pulse"
MM = .0254
PDF = "https://datasheet.lcsc.com/datasheet/pdf/"
# Dimensions transcribed from the individual manufacturers' recommended land patterns.
SOURCES = {
    "usb": dict(file="C283540.pdf", page="1", url=PDF+"26d9c5bff410f020782d77a1fd4062b2.pdf",
                sha256="e38df7ca56f6fa10a78f0c84ee40d26c90af25a1c6c3a692508e46bee2ee11d1"),
    "rgb": dict(file="C2843868.pdf", page="9 / 4", url=PDF+"c7b4bb8841da5973ba31f9cd1a1b23d8.pdf",
                sha256="90013a22e93332e0329fac4b2ac6c0a08290e5b4e9828270227f2c4f1ce760a2"),
    "key": dict(file="C318884.pdf", page="1", url=PDF+"56c8799ae5193945a16a1ffbe378246a.pdf",
                sha256="64b75233cadaceb75ab3f3e33b532af8d04de98821c910ea13eb76c5fd1eed34"),
    "ldo": dict(file="ap.pdf", page="1–2", url="https://www.diodes.com/assets/Datasheets/AP2112.pdf",
                sha256="ef8d376f2ec356e29172eb9e053819a0ebdcc576dba7fc9ab0505c568427920f"),
}


def measurements(fp, ref):
    """mm, in footprint local axes. Angle/slot conventions are specific to these libraries."""
    out = []
    for pad in records(fp,"PAD").values():
        require(pad["padAngle"] == 0 and not pad["specialPad"] and
                max(abs(pad[k])*MM for k in ("padOffsetX","padOffsetY")) < .001, f"Unsupported {ref} pad")
        d = pad["defaultPad"]
        row = dict(pin=pad["num"], x=pad["centerX"]*MM, y=pad["centerY"]*MM,
                   w=d["width"]*MM, h=d["height"]*MM)
        if pad["hole"]:
            h = pad["hole"]
            require(h["holeType"] == "SLOT" and pad["relativeAngle"] == 90 and pad["plated"], "Slot orientation")
            row.update(slot_w=h["height"]*MM, slot_h=h["width"]*MM)
        out.append(row)
    return out


def dimension(rows, key, label, value, target, tol=None):
    rows.append(dict(label=label, key=key, actual=round(value,3), target=target,
                     delta=round(value-target,3), tolerance=tol,
                     outside=None if tol is None else abs(value-target) > tol + .0005))


def footprint(fp, ref, origin, bottom):
    pads = measurements(fp,ref)
    rows = []
    usb = ref == "USB1"
    led = ref == "LED1"
    def compare(key, label, value, target):
        dimension(rows, key, label, value, target, .05 if usb else None)
    def common(group, field):
        values = [p[field] for p in group]
        require(max(values)-min(values)<.001, f"Nonuniform {ref} {field}")
        return sum(values)/len(values)
    def span(group, axis):
        return max(p[axis] for p in group) - min(p[axis] for p in group)
    if usb:
        shell = [p for p in pads if p["pin"]=="0"]
        pins = sorted((p for p in pads if p["pin"]!="0"), key=lambda p:p["pin"])
        require(len(shell)==4 and [p["pin"] for p in pins]==list("123456"),"USB pad count")
        compare("length","1–6 脚长度",common(pins,"h"),1.6)
        for i,(net,w,pitch) in enumerate((("GND",.90,5.50),("VBUS",.8,3.04),("CC",.7,1.0))):
            pair = [pins[i],pins[-i-1]]
            compare(net,net+" 宽",common(pair,"w"),w)
            compare(net+"_pitch",net+" 中心距",span(pair,"x"),pitch)
        for key,label,value in (("slot_w","槽宽",.5),("slot_h","槽长",1.2),("w","外壳焊盘宽",1),("h","外壳焊盘长",1.7)):
            compare(key,label,common(shell,key),value)
        compare("pitch_x","外壳孔横距",span(shell,"x"),8.64)
        compare("pitch_y","外壳孔纵距",span(shell,"y"),3.80)
        compare("offset","焊盘上沿至上排槽心",common(pins,"y")+common(pins,"h")/2-max(p["y"] for p in shell),.98)
        require(origin["angle"] == 0,"USB board transform")
        edge = (origin["y"]-bottom)*MM+min(p["y"] for p in shell)
        return dict(ref=ref, source="usb", rows=rows, edge_mm=round(edge,3))
    require(len(pads)==(6 if led else 4) and all("slot_w" not in p for p in pads), f"{ref} pad count")
    w,h = common(pads,"w"),common(pads,"h")
    x,y = span(pads,"x"),span(pads,"y")
    compare("width","单垫宽",w,1.30 if led else 1.0)
    compare("height","单垫高",h,1.2 if led else .75)
    compare("pitch_x","横向中心距",x,4.4 if led else 6)
    compare("pitch_y","相邻行距",y/(2 if led else 1),1.70 if led else 3.75)
    compare("bbox_x","外包络宽",x+w,5.7 if led else 7)
    compare("bbox_y","外包络高",y+h,4.6 if led else 4.5)
    return dict(ref=ref, source="rgb" if led else "key", rows=rows)


def assess(folder=FOLDER):
    project = load(folder/"evidence/inventory.json")["project"]
    require(project in {"BoardCraft_F_Pulse","BoardCraft_F_Pulse_R2"},"Unknown Pulse board")
    r2 = project.endswith("_R2")
    pcb = folder/project/"pcb/PCB1.epcb2"
    bom = load(folder/"bom.json")
    _, board, footprints = native(pcb,"PCB","FOOTPRINT")
    _, _, devices = native(pcb,"PCB","DEVICE")
    by_ref = {r:i for i,r in attrs(board,"Designator").items()}
    def material(ref):
        return devices[attrs(board,"Device")[by_ref[ref]]]["META","META"]["attributes"]
    edge, = [v for v in records(board,"POLY").values() if v["layerId"]==11]
    require(edge["path"] == [100,100,"L",2300,100,2300,1900,100,1900,100,100], "Pulse board outline changed")
    patterns = {}
    for ref,code in (("USB1","C283540"),("LED1","C2843868"),("SW1","C318884"),("SW2","C318884")):
        i = by_ref[ref]
        require(material(ref)["LCSC Purchase Code" if r2 else "Supplier Part"] == bom[ref]["lcsc"] == code, f"Drawing no longer applies to {ref}")
        fp = footprints[attrs(board,"Footprint")[i]]
        patterns[ref] = footprint(fp,ref,board["COMPONENT",i],edge["path"][1])
    require(material("U1")["Manufacturer Part"] == "AP2112K-3.3TRG1", "Different regulator")
    caps = []
    for ref,rail in (("C1",5.25),("C3",3.37)):
        data = material(ref)
        require(data["Tolerance"]=="±10%" and data["Value"].endswith("uF") and
                data["Voltage Rating"]=="25V" and data["Temperature Coefficient"]=="X5R", f"Check {ref} material")
        nominal = float(data["Value"][:-2])
        caps.append(dict(ref=ref,rail_v=rail,part=data["Manufacturer Part"],nominal_uf=nominal,
                         after_tolerance_uf=round(nominal*.90,2),budget_uf=1,
                         minimum_retention_pct=round(100/(nominal*.9),2),effective_uf=None))
    report = dict(project=project, revision="R2" if r2 else "R1", production_release=False,
                status="needs_review", pcb_sha256=sha(pcb), bom_sha256=sha(folder/"bom.json"),
                sources=SOURCES, patterns_mm=patterns, capacitors=caps, issues=[
        dict(title="USB-C 焊盘与插合", refs=["USB1"], source="usb",
             action="按外壳槽心对齐端子图，确认插合深度、焊脚覆盖与电镀后槽宽。向供应商确认 2.60 mm 基线含义。"),
        dict(title="RGB 焊盘与亮度", refs=["LED1"], source="rgb",
             action="核实 1 脚、钢网及焊端覆盖。数据表在 20 mA 测试，需在实际 3.3 V、560 Ω 条件下测三色亮度。"),
        dict(title="按键焊端重叠量", refs=["SW1","SW2"], source="key",
             action="核对引脚公差及两排焊端覆盖。0.05 mm 的节距差本身不能判定不可焊。"),
        dict(title="稳压器有效电容", refs=["C1","C3"], source="ldo",
             action="按输入、输出各 1 µF 预算，补齐偏压、温度和老化降容数据，实测负载阶跃。")],
                unit="mm", hardware_tested=False)
    if r2:
        from pulse_revision import patterns
        report["pattern_audit"]=patterns(pcb)
        report["issues"][0].update(title="USB-C 插合深度",action="推荐焊盘与槽孔的 CAD 标称值一致。向供应商确认 2.60 mm 基线、镀后槽宽及插合深度。")
        report["issues"][1].update(title="RGB 亮度与钢网",action="六垫几何已对齐。复核钢网与极性，实测 3.3 V、560 Ω 条件下三色亮度。")
        report["issues"][2].update(title="按键装配",action="两键行距已调整至 3.75 mm。确认实物焊脚覆盖与装配可达性。")
    return report


def verify(folder=FOLDER):
    report = assess(folder)
    require(report == load(folder/"evidence/preflight.json"),"Stale preflight.json")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--r2", action="store_true", help="Review Pulse R2")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Verify the saved comparison, not release readiness")
    mode.add_argument("--write", action="store_true", help="Rebuild the independent comparison")
    mode.add_argument("--require-ready", action="store_true", help="Exit 2 if manufacturing review is pending")
    parser.add_argument("--pdf-dir",type=Path,help="Optionally compare SHA-256 of locally obtained drawings")
    args = parser.parse_args()
    if args.pdf_dir:
        for source in SOURCES.values():
            require(sha(args.pdf_dir/source["file"]) == source["sha256"], "PDF revision "+source["file"])
    folder = ROOT/"examples/F_Pulse_R2" if args.r2 else FOLDER
    if args.write:
        report = assess(folder)
        (folder/"evidence/preflight.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    else:
        report = verify(folder)
    print("Pulse",report["revision"],"| drawing comparison reproducible | production HOLD")
    for item in report["issues"]:
        print("  "+", ".join(item["refs"])+" : "+item["title"])
    return 2 if args.require_ready and not report["production_release"] else 0


if __name__=="__main__":
    try:
        sys.exit(main())
    except INPUT_ERRORS as e:
        print(f"Verification blocked: {e}",file=sys.stderr)
        sys.exit(1)
