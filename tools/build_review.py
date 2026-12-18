"""Build a script-only, file:// compatible evidence index. Use --check to detect drift."""
import argparse
import json
from pathlib import Path
import sys

from contest_audit import ROOT, review
from contest_pins import attrs, load, native, records, require
from project_gate import run

OUT = ROOT / "review"


def board_scene(pcb):
    _, board, footprints = native(pcb,"PCB","FOOTPRINT")
    pads, lines, vias, labels, holes = [], [], [], [], []
    refs, fps = attrs(board,"Designator"), attrs(board,"Footprint")
    for k,t in records(board,"PAD_NET").items():
        _,i,n,pid = json.loads(k)
        part = board["COMPONENT",i]
        fp = footprints[fps[i]]
        p = fp["PAD",pid]
        shape = p["defaultPad"]
        hole = p.get("hole") or {}
        pads.append([refs[i]+"."+n,t["padNet"],part["x"],part["y"],part["angle"],
                     p["centerX"],p["centerY"],p["padAngle"],shape["width"],shape["height"],
                     shape["padType"],hole.get("width",0),hole.get("height",0)])
    for v in records(board,"LINE").values():
        lines.append([v[k] for k in ("netName","layerId","startX","startY","endX","endY","width")])
    for v in records(board,"VIA").values():
        vias.append([v[k] for k in ("netName","centerX","centerY","viaDiameter","holeDiameter")])
    for v in records(board,"PAD").values():
        holes.append([v["centerX"],v["centerY"],v["hole"]["width"]])
    for v in list(records(board,"STRING").values())+list(records(board,"ATTR").values()):
        if v.get("text") or v.get("valueVisible"):
            labels.append([v.get("text") or v["value"],v["x"],v["y"],v["fontSize"]])
    return dict(pads=pads,lines=lines,vias=vias,labels=labels,holes=holes)


def build(pulse_only=False):
    history = [] if pulse_only else load(ROOT/"evidence/contest-audit/results.json")["cases"]
    sources = [("F","Pulse 温度交互板","examples/F_Pulse")]
    names = [("A","按键指示灯"), ("B","STM32 最小系统"), ("C","GD32E230 开发板"),
             ("D","电流输出 · 原图"),("E","G474 开发板"),("D′","电流输出 · 修正")]
    if not pulse_only:
        sources += [(key,title,old["folder"]) for (key,title),old in zip(names,history,strict=True)]
    profiles = load(ROOT/"profiles/contest-examples.json")
    rows = []
    for key,title,folder in sources:
        base = ROOT/folder
        ev = base/"evidence"
        inv = load(ev/"inventory.json")
        name = inv["project"]
        result = run(base) if key == "F" else review(base,profiles.get(name,{}),True)
        checks = result["checks"]
        frames = load(base/"gif_frames/manifest.json")
        row = dict(key=key, title=title, base="../"+folder+"/", name=name,
                   rev=inv["revision"], state=result["status"], digest=inv["source_sha256"],
                   nets=len(inv["nets"]), frames=[{k:v[k] for k in ("stage","action","file","components","lines","wires","vias")}
                       for v in frames], checks=checks, gif=key[0],
                   report="evidence/project-gate.json" if key=="F" else None)
        if key == "F":
            saved = load(ev/"project-gate.json")
            require(saved["sources"] == result["sources"] and saved["status"] == result["status"] == "ok"
                    and saved["checks"]["engineering"].get("recomputed"),
                    "Regenerate project-gate.json with --recompute before publishing")
            row.update(scene=board_scene(next((base/name).rglob("*.epcb2"))),
                       bom=load(base/"bom.json"),measure=load(ev/"geometry.json")["component_measurements"],
                       stages={s:load(ev/f"stage-{s}.json")["checks"] for s in ("layout","final")},
                       loops=load(ev/"copper.json")["loops"])
        else:
            diff = load(ev/"workbuddy.json")
            row["comparison"] = {k:diff[k] for k in ("workbuddy","codex")}
        rows.append(row)
    return "window.CASES = " + json.dumps(rows,ensure_ascii=False,separators=(",",":")).replace("<", r"\u003c") + ";\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--pulse-only",action="store_true",help="Standalone F assessment archive")
    args = parser.parse_args()
    out = OUT/"data.js"
    payload = build(args.pulse_only or (ROOT/"PULSE_ONLY").is_file())
    if args.check:
        require(out.read_text(encoding="utf8")==payload, "Rebuild review/data.js")
    else:
        OUT.mkdir(exist_ok=True)
        out.write_text(payload,encoding="utf8")
    print("Review index matches saved evidence",len(payload))
