"""Rebuild and check independent A and B copies using JLCEDA Pro CLI."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import tempfile

from contest_audit import ROOT
from contest_pins import load, readback, require
from live_pulse import files, hashes, inspect_copy, command

CASES = {"A": ROOT/"examples/A_Button_LED/repro_codex",
         "B": ROOT/"examples/B_STM32_MinSys/repro_codex"}
LOG = ROOT/"evidence/transfer-cli.json"


def validate(folder, data):
    ev = folder/"evidence"
    source = folder/load(ev/"inventory.json")["project"]
    require(hashes(source) == data["sources"] and data["name"] == source.name,
            "Mismatch between CLI sources and project")
    require(datetime.fromisoformat(data["utc"]).tzinfo and data["tool"].startswith("JLCEDA Pro "),
            "Incomplete CLI metadata")
    sch, pcb = data["schematic"], data["pcb"]
    saved_sch = load(ev/"schematic.json")
    archived = load(ev/"pcb.json")
    require(sch["pins"] == pcb["pins"] == saved_sch["pins"] == archived["pins"],
            "Live pin or UID mismatch")
    require(all(e["type"] == "warn" for e in sch["drc"]), "Schematic error or unsupported severity")
    require(sch["drc"] == saved_sch["drc"], "Review changed schematic warnings")
    require(pcb["drc"] == [] and pcb["rat"] == {"items":[], "hasMore":False, "total":0},
            "Board DRC or ratlines")
    require((pcb["lines"],pcb["via"])==(archived["lines"],archived["via"]), "Routing count mismatch")
    return dict(pins=len(readback(sch)), warnings=[e["rule"] for e in sch["drc"]],
                pcb_drc=len(pcb["drc"]),rat=pcb["rat"]["total"], tool=data["tool"], utc=data["utc"])


def inspect(folder, pcb_check=None):
    project = load(folder/"evidence/inventory.json")["project"]
    require(project in {"BoardCraft_A_Codex","BoardCraft_B_Codex","BoardCraft_B_R2"}, "Unknown project")
    source = folder/project
    original = hashes(source)
    tool = next(s.strip() for s in command("--help").splitlines() if s.strip().startswith("JLCEDA Pro "))
    with tempfile.TemporaryDirectory(prefix="BC-transfer-") as tmp:
        target = Path(tmp)/project
        for name in files(target):
            (target/name).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(source/name, target/name)
        require(hashes(target)==original, "Copy mismatch")
        sch, pcb = inspect_copy(target, pcb_check)
    require(hashes(source)==original, 'Source changed during CLI check')
    return dict(name=project, utc=datetime.now(timezone.utc).isoformat(), tool=tool, sources=original,
                schematic=sch, pcb=pcb)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,help="Save new evidence without overwriting any file")
    parser.add_argument("--b-r2",action="store_true",help="Inspect only the independent STM32 revision")
    args=parser.parse_args()
    require(not args.out or not args.out.exists(),"Choose a new output file")
    cases={"B_R2":ROOT/"examples/B_STM32_R2"} if args.b_r2 else CASES
    data={}
    for key,folder in cases.items():
        data[key]=inspect(folder)
        print(key,validate(folder,data[key]),flush=True)
    if args.out:
        with args.out.open("x",encoding="utf-8",newline="\n") as f:
            json.dump(data,f,ensure_ascii=False,indent=2)
            f.write("\n")
