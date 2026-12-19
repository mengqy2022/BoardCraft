"""Build a script-only, file:// compatible evidence index. Use --check to detect drift."""
import argparse
import json
from pathlib import Path
import sys

from contest_audit import ROOT, review
from contest_pins import attrs, load, native, records, require
from project_gate import run
from pulse_preflight import verify
from live_pulse import validate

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
                     shape["padType"],hole.get("width",0),hole.get("height",0),p.get("relativeAngle",0),
                     p["padOffsetX"],p["padOffsetY"]])
    for ident,v in records(board,"LINE").items():
        lines.append([v[k] for k in ("netName","layerId","startX","startY","endX","endY","width")]+["line:"+ident])
    for ident,v in records(board,"VIA").items():
        vias.append([v[k] for k in ("netName","centerX","centerY","viaDiameter","holeDiameter")]+["via:"+ident])
    for v in records(board,"PAD").values():
        holes.append([v["centerX"],v["centerY"],v["hole"]["width"]])
    for v in list(records(board,"STRING").values())+list(records(board,"ATTR").values()):
        if v.get("text") or v.get("valueVisible"):
            labels.append([v.get("text") or v["value"],v["x"],v["y"],v["fontSize"]])
    return dict(pads=pads,lines=lines,vias=vias,labels=labels,holes=holes)


def build(pulse_only=False, transfer=False):
    history = [] if pulse_only or transfer else load(ROOT/"evidence/contest-audit/results.json")["cases"]
    sources = [("F","Pulse 温度交互板","examples/F_Pulse")]
    names = [("A","按键指示灯"), ("B","STM32 最小系统"), ("C","GD32E230 开发板"),
             ("D","电流输出 · 原图"),("E","G474 开发板"),("D′","电流输出 · 修正")]
    if transfer:
        from live_transfer import CASES
        sources.extend((key,title,CASES[key].relative_to(ROOT).as_posix()) for key,title in names[:2])
    elif not pulse_only:
        folders = {v["project"]:v["folder"] for v in history}
        require(len(folders) == len(history) == len(names), "Unexpected historical index")
        for key,title in names:
            project = "BoardCraft_D_U6_GND" if key=="D′" else f"BoardCraft_{key}_Codex"
            sources.append((key,title,folders[project]))
    sources.append(("F","Pulse 温度交互板","examples/F_Pulse_R2"))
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
            require(saved["status"] == result["status"] == "ok" and
                    saved["checks"]["engineering"].get("recomputed") is True,
                    "Regenerate project-gate.json with --recompute before publishing")
            saved["checks"]["engineering"]["recomputed"] = False
            require(saved == result, "Stale project-gate.json fields")
            row.update(scene=board_scene(base/name/"pcb/PCB1.epcb2"),
                       preflight=verify(base), live=validate(load(ev/"live-cli.json"),base),
                       bom=load(base/"bom.json"),measure=load(ev/"geometry.json")["component_measurements"],
                       stages={s:load(ev/f"stage-{s}.json")["checks"] for s in ("layout","final")},
                       loops=load(ev/"copper.json")["loops"])
        else:
            diff = load(ev/"workbuddy.json")
            row["comparison"] = {k:diff[k] for k in ("workbuddy","codex")}
        rows.append(row)
    rows[0]["r2"]=rows.pop()
    return "window.CASES = " + json.dumps(rows,ensure_ascii=False,separators=(",",":")).replace("<", r"\u003c") + ";\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--pulse-only",action="store_true",help="Standalone F assessment archive")
    args = parser.parse_args()
    out = OUT/"data.js"
    payload = build(args.pulse_only or (ROOT/"PULSE_ONLY").is_file(),
                    not args.pulse_only and (ROOT/"TRANSFER_REVIEW").is_file())
    if args.check:
        require(out.read_text(encoding="utf8")==payload, "Rebuild review/data.js")
    else:
        OUT.mkdir(exist_ok=True)
        out.write_text(payload,encoding="utf8")
    print("Review index matches saved evidence",len(payload))
