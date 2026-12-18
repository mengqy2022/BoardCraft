"""Exercise the offline lab in Chrome and optionally record actual browser states."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

import record_pulse as capture
from contest_pins import require
from pulse_lab import SCENARIOS, replay, verify


def click(page, selector):
    page.js(f'document.querySelector("{selector}").click()')
    require(page.js("byId('error').hidden && !byId('lab').hidden"), "Lab evidence mismatch")


def exercise(page, trials):
    js=page.js
    for w,h in ((390,844),(1190,850),(1480,1020)):
        page.size(w,h)
        total=0
        for i,key in enumerate(SCENARIOS):
            click(page,f"#scenarios button:nth-child({i+1})")
            require(js("key")==key and js("byId('reading').dataset.code")=="OK", "Wrong scenario")
            for j,row in enumerate(trials[key]):
                click(page,f"#choices button:nth-child({j+1})")
                require(js("byId('reading').dataset.code")== (row["code"] or "OK"), key)
                require(js("document.body.scrollWidth<=innerWidth && !!document.querySelector('#graphic svg')"),
                        f"{w} {key} overflow")
                total+=1
            click(page,"#restore")
            require(js("byId('reading').dataset.code")=="OK", "Restore failed")
        require(js("byId('meter').value")==6, "Progress incomplete")
        print(w, total, "inputs and six recoveries OK")
    with tempfile.TemporaryDirectory(prefix="Pulse-lab-log-") as temp:
        page.send("Browser.setDownloadBehavior",behavior="allow",downloadPath=temp)
        click(page,"#save")
        output=Path(temp)/"Pulse-R2-lab.json"
        for _ in range(50):
            if output.exists():
                break
            time.sleep(.1)
        report=json.loads(output.read_text(encoding="utf-8"))
        require(report==js("report()") and set(report["restored"])==set(SCENARIOS)
                and not report["production_release"] and not report["live_eda"],"Export differs")
    js("lab.trials.pin[2].code='WRONG'; select('pin'); byId('inject').click()")
    require(js("byId('lab').hidden && !byId('error').hidden"),"Stale lab should block")
    print("Downloaded JSON and inconsistent evidence checks OK")


def render(page, video, preview):
    page.size(1440,1040)
    with tempfile.TemporaryDirectory(prefix="Pulse-lab-frames-") as tmp:
        entries=[]
        for i,key in enumerate(SCENARIOS):
            for stage,seconds,selector in (("base",1.5,f"#scenarios button:nth-child({i+1})"),
                                           ("inject",4,"#inject"),("restore",1.5,"#restore")):
                click(page,selector)
                shot=page.shot()
                name=f"{i}-{stage}.png"
                shot.save(Path(tmp)/name)
                if preview and i==0 and stage=="inject":
                    shot.save(preview)
                entries.extend(["file "+name,"duration "+str(seconds)])
        require(page.js("byId('meter').value")==6, "Recording did not complete")
        if video:
            entries.append("file "+name)
            (Path(tmp)/"frames.txt").write_text("\n".join(entries)+"\n",encoding="ascii")
            subprocess.run(["ffmpeg","-nostdin","-v","error","-n","-f","concat","-i","frames.txt",
                            "-vf","fps=12,format=yuv420p","-c:v","libx264","-threads","3",
                            "-crf","16","-preset","veryfast","-frames:v","504","-movflags","+faststart",
                            str(video.resolve())],cwd=tmp,check=True,timeout=150)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser",default=shutil.which("google-chrome") or shutil.which("chromium") or
                        str(Path(os.getenv("ProgramFiles","."))/"Google/Chrome/Application/chrome.exe"))
    parser.add_argument("--video",type=Path)
    parser.add_argument("--preview",type=Path)
    args=parser.parse_args()
    for out in (args.video,args.preview):
        require(not out or not out.exists(),f"Choose a new path: {out}")
    report=replay()
    verify(report)
    ready="document.querySelector('#graphic svg') || !document.getElementById('error').hidden"
    with capture.browser(args.browser,"lab.html",ready) as page:
        exercise(page, report["trials"])
    if args.video or args.preview:
        with capture.browser(args.browser,"lab.html",ready) as page:
            render(page,args.video,args.preview)
