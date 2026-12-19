"""Run JLCEDA Pro CLI full checks on a private copy of the archived Pulse R1 or R2."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from contest_audit import ROOT, INPUT_ERRORS
from contest_pins import load, require, sha, readback
from project_gate import run

FOLDER = ROOT/"examples/F_Pulse"
NAME = "BoardCraft_F_Pulse"
FILES = (NAME+".eprj3", "sch/Main/Main.ecfg", "sch/Main/P1.esch2", "pcb/PCB1.epcb2")
ACTIVATE = """
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let pages;
for(let i=0;i<20;i++){pages=await eda.METHOD(); if(pages?.length)break; await sleep(500)}
if(pages?.length!==1)throw Error('Expected single page');
const doc=pages[0].uuid, ui=eda.dmt_EditorControl, tab=await ui.openDocument(doc);
await Promise.race([ui.waitForDocumentReady(doc),sleep(2000)]);
await ui.activateDocument(tab);return true
"""
PINS = """
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function pins(raw){
 const data=typeof raw==='string'?JSON.parse(raw):raw;
 const out={};
 for(const [uid,c] of Object.entries(data.components)){
   const r=c.props.Designator;
   if(!r||out[r])throw Error('Ambiguous reference');
   out[r]={uid,pins:Object.fromEntries(Object.entries(c.pinInfoMap).map(([k,p])=>[k,p.net||""]))};
 }
 return out;
}
"""
SCH = PINS+"""
await eda.sch_Document.waitForAllDocsConsistent();
return {pins:pins(await eda.sch_Netlist.getNetlist('JLCEDA')),drc:await eda.sch_Drc.check(true,false,true)}
"""
PCB = PINS+"""
await eda.pcb_PrimitivePour.rebuildAllCopperRegions(); await sleep(1200);
const drc=await eda.pcb_Drc.check(true,false,true);
await eda.pcb_Document.startCalculatingRatline(); await sleep(900);
return {pins:pins(await eda.pcb_Net.getNetlist()),drc,rat:await eda.pcb_Document.getRatlines(),
        lines:(await eda.pcb_PrimitiveLine.getAll()).length,via:(await eda.pcb_PrimitiveVia.getAll()).length}
"""


def command(*args):
    return subprocess.run(["lceda-pro", *map(str,args)],capture_output=True,timeout=125,
                          encoding="utf-8",errors="replace",check=True).stdout


def cli(*args):
    output = command(*args)
    result = json.loads(next(line for line in reversed(output.splitlines()) if line.startswith('{"ok"')))
    require(result["ok"] is True, str(result.get("error"))[:240])
    return result["value"]


def files(directory):
    return (directory.name+".eprj3", *FILES[1:])


def hashes(directory):
    return {path:sha(directory/path) for path in files(directory)}


def inspect_copy(target, pcb_check=None):
    idle_before = cli("doctor").get("connected") is False
    sid = cli("open","--path",target/files(target)[0],"--headless","true")["sessionId"]
    def invoke(js):
        return cli("invoke","--session",sid,"--timeout","105000","--code",js)
    try:
        time.sleep(3)
        invoke(ACTIVATE.replace("METHOD","dmt_Schematic.getAllSchematicPagesInfo"))
        sch = invoke(SCH)
        invoke(ACTIVATE.replace("METHOD","dmt_Pcb.getAllPcbsInfo"))
        if pcb_check is not None:
            session, = [s for s in cli('session','list') if s['sessionId']==sid]
            require(session['origin']=='cli' and session['headless'] is True and
                    Path(session['path']).resolve()==(target/files(target)[0]).resolve(), 'Not the isolated CLI session')
            return sch, pcb_check(invoke)
        return sch, invoke(PCB)
    finally:
        cli("session","close","--session",sid,"--destroy")
        # A cold CLI launch can leave a busy owner process after the editor closes.
        # Only stop a new server whose entire session list belongs to this copy.
        if idle_before and cli("doctor").get("connected") is True:
            sessions = cli("session","list")
            if all(row["sessionId"] == sid and row["status"] == "closed" and
                   row["origin"] == "cli" and row["headless"] is True and
                   Path(row["path"]).resolve() == (target/files(target)[0]).resolve() for row in sessions):
                cli("stop")


def validate(report, folder=FOLDER):
    require(report["sources"] == hashes(folder/load(folder/"evidence/inventory.json")["project"]), "Live check belongs to another revision")
    sch, pcb = report["sch"], report["pcb"]
    archive = load(folder/"evidence/pcb.json")
    require(sch["drc"] == pcb["drc"] == [], "Non-empty live DRC")
    require(pcb["rat"] == dict(items=[],hasMore=False,total=0), "Unrouted or incomplete ratline calculation")
    require(sch["pins"] == pcb["pins"] == archive["pins"] == load(folder/"evidence/schematic.json")["pins"],
            "Live pin map or UID differs")
    require((pcb["lines"], pcb["via"]) == (archive["lines"], archive["via"]), "Routing changed")
    require(report["method"] == "CLI copy / rebuildAllCopperRegions / check(true,false,true) / getRatlines"
            and report["tool"].startswith("JLCEDA Pro ") and datetime.fromisoformat(report["utc"]).tzinfo,
            "Incomplete live audit metadata")
    return dict(tool=report["tool"], utc=report["utc"], pins=len(readback(sch)),
                sch=len(sch["drc"]), pcb=len(pcb["drc"]), rat=pcb["rat"]["total"])


def check(folder=FOLDER):
    name = load(folder/"evidence/inventory.json")["project"]
    require(name in {NAME,NAME+"_R2"}, "Unexpected project")
    require(run(folder)["status"]=="ok", "Offline gate blocked")
    tool = next(s.strip() for s in command("--help").splitlines() if s.strip().startswith("JLCEDA Pro "))
    sources = hashes(folder/name)
    with tempfile.TemporaryDirectory(prefix="BoardCraft-") as tmp:
        target = Path(tmp)/name
        for path in files(target):
            (target/path).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(folder/name/path,target/path)
        require(hashes(target)==sources, "Copy mismatch")
        sch, pcb = inspect_copy(target)
    return dict(utc=datetime.now(timezone.utc).isoformat(), tool=tool, sources=sources,
                method="CLI copy / rebuildAllCopperRegions / check(true,false,true) / getRatlines",
                sch=sch, pcb=pcb)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,help="New JSON file, never overwrites an existing file")
    parser.add_argument("--r2", action="store_true",help="Recheck the independent R2 project")
    args = parser.parse_args()
    folder = ROOT/"examples/F_Pulse_R2" if args.r2 else FOLDER
    try:
        report = check(folder)
        print(validate(report,folder))
        if args.out:
            with args.out.open("x", encoding="utf-8") as out:
                json.dump(report,out,ensure_ascii=False,indent=2)
                out.write("\n")
    except INPUT_ERRORS + (subprocess.SubprocessError,) as e:
        print("Live verification blocked:",str(e)[:280],file=sys.stderr)
        sys.exit(1)
