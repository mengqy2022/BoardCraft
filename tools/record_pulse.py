"""Capture the real local review UI with a private headless Chrome profile. Optional video export."""
import argparse
import base64
from contextlib import contextmanager
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import urllib.request

from PIL import Image, ImageDraw, ImageFont

from build_review import ROOT, build
from contest_pins import require


class Page:
    def __init__(self, socket):
        self.socket = socket
        self.seq = 0

    def send(self, method, **params):
        self.seq += 1
        self.socket.send(json.dumps(dict(id=self.seq,method=method,params=params)))
        while True:
            result = json.loads(self.socket.recv(timeout=15))
            if result.get("id") == self.seq:
                require("result" in result, str(result.get("error"))[:240])
                return result["result"]

    def js(self, code):
        response = self.send("Runtime.evaluate",expression=code,returnByValue=True,awaitPromise=True)
        require("exceptionDetails" not in response,str(response.get("exceptionDetails"))[:350])
        return response["result"].get("value")

    def size(self,w,h):
        self.send("Emulation.setDeviceMetricsOverride",width=w,height=h,mobile=False,deviceScaleFactor=1)
        self.js("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))")
        require(self.js("document.body.scrollWidth <= innerWidth && [...document.querySelectorAll('#panels')].every(p=>p.scrollWidth<=p.clientWidth)"),
                f"Overflow at {w} px")

    def shot(self):
        self.js("Promise.all(Array.from(document.images, img=>img.decode())).then(()=>document.fonts.ready).then(()=>true)")
        return Image.open(io.BytesIO(base64.b64decode(self.send("Page.captureScreenshot",format="png")["data"]))).convert("RGB")


@contextmanager
def browser(exe, name="index.html", ready="!!document.querySelector('#sheet svg')"):
    try:
        from websockets.sync.client import connect
    except ImportError as exc:
        raise SystemExit("缺少可选依赖 websockets：请执行 python -m pip install websockets；"
                         "离线单测与规则检查不需要此依赖") from exc
    with tempfile.TemporaryDirectory(prefix="Pulse-Chrome-") as temp:
        target = (ROOT/"review"/name).as_uri()
        args = [exe,"--headless=new","--disable-gpu","--no-first-run","--disable-background-networking",
                "--no-default-browser-check","--user-data-dir="+temp,"--remote-debugging-port=0",target]
        proc = subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        try:
            file = Path(temp)/"DevToolsActivePort"
            for _ in range(100):
                if file.exists() and file.stat().st_size:
                    break
                time.sleep(.1)
            endpoint = "http://127.0.0.1:"+file.read_text().splitlines()[0]+"/json/list"
            for _ in range(50):
                with urllib.request.urlopen(endpoint,timeout=4) as request:
                    tab = next((t for t in json.load(request) if t["url"]==target),None)
                if tab:
                    break
                time.sleep(.1)
            require(tab,"No local review tab")
            with connect(tab["webSocketDebuggerUrl"],max_size=8000000,proxy=None) as conn:
                page = Page(conn)
                try:
                    for _ in range(60):
                        if page.js("document.readyState==='complete' && ("+ready+")"):
                            break
                        time.sleep(.1)
                    yield page
                finally:
                    conn.send(json.dumps(dict(id=0,method="Browser.close")))
        finally:
            try:
                proc.wait(8)
            except subprocess.TimeoutExpired:
                proc.terminate()
                proc.wait(8)


def smoke(page):
    js = page.js
    for w,h in ((390,844),(1190,850),(1480,1020)):
        page.size(w,h)
        js("selectCase(0,'R1'); compareRevisions()")
        require(js("$('summary').innerText.includes('24 / 24') && document.body.scrollWidth <= innerWidth"),
                "Comparison panel")
        for i in range(4):
            js(f"document.querySelectorAll('#targets button')[{i}].click()")
            require(js("$('twins').querySelectorAll('[data-drawing]').length")==2,"Twin overlays")
        require(js("$('guide').click();$('twins').querySelectorAll('[data-drawing]').length")==0,"Guide toggle")
        js("$('guide').click();$('leave').click();$('alert').querySelector('button').click()")
        for i,ref in enumerate(("USB1","LED1","SW1","C1")):
            js(f'document.querySelectorAll(".issues button")[{i}].click()')
            require(js("selected")==ref and js("!!document.querySelector('#sheet [data-drawing]')")==(i<3),ref)
            require(js("""(()=>{const box=$('viewport').getBoundingClientRect(),
                p=document.querySelector('#sheet rect[data-ref="'+selected+'"]').getBoundingClientRect();
                return p.left>=box.left&&p.right<=box.right&&p.top>=box.top&&p.bottom<=box.bottom})()"""),
                    f"{ref} not framed at {w}")
        js("showPanel('loops')")
        for i in range(7):
            js(f'document.querySelectorAll("#branches button")[{i}].click()')
            require(js("document.querySelectorAll('#sheet circle[fill=\"#63ecff\"]').length")==2,"Return via count")
        js("showPanel('simulate')")
        require(js("$('uart').textContent")=="ADC=2048 T=25 SET=25","NTC nominal")
        require(js("$('up').click();$('up').click();$('lamp').textContent.includes('蓝灯')"),"Cold")
        require(js("$('temperature').value=50;$('temperature').oninput();$('lamp').textContent.includes('红灯')"),"Hot")
        for value,raw in (("open",4095),("short",0)):
            require(js(f"$('sensor').value='{value}';$('sensor').onchange();$('uart').textContent")
                    ==f"ADC={raw} T=FAULT SET=27",value)
        require(js("showPanel('stage');$('checks').childElementCount")==26,"Final checks")
        require(js("$('stage').value='layout';$('stage').onchange();$('checks').childElementCount")==11,"Layout checks")
        require(js("choosePart('RT1');$('parts').childElementCount")==36,"Parts")
        js("switchMode('PCB'); $('play').click()")
        time.sleep(1.15)
        require(js("pause();frame")>=1,"PCB playback")
        require(js("switchMode('SCH');$('prev').click();frame")==9,"SCH playback")
        require(js("selectCase(4);$('alert').textContent.includes('VSS/VSSA')"),"D warning")
        require(js("selectCase(6);$('alert').textContent.includes('GND')"),"D fix")
        print("UI checks passed",w)
    js("selectCase(0);scrollTo(0,0)")


def scenes(page):
    def frame(action,seconds):
        if action:
            page.js(action)
        return page.shot(),seconds
    yield "看懂一块板","双层温度交互板\n36 个器件，22 个网络\n\n用 10 组检查复核\n工程的设计证据。",frame("",4)
    for stage,title,desc in [
        ("SCH","从电路开始","USB-C 仅提供电源。\n热敏电阻与固定电阻\n组成分压器，送入 PA0。\n\n嘉立创原生图元回放"),
        ("PCB","从布局到布线","先检查装配与旁路，\n再布线、铺铜，\n加泪滴后重铺复查。\n\n嘉立创原生图元回放")]:
        count=page.js(f"switchMode('{stage}');batch.length")
        for i in range(count):
            yield title,desc,frame(f"seek({i})",2 if i==count-1 else .5)
    yield "追踪去耦回路","选中 C7 和 U2 的 48 脚。\n黄色是供电铜线，\n青色是地脚与过孔。\n\n铜路连通性可核查。",frame("showPanel('loops')",4)
    yield "核实回地","再看 VDDA 的 C9。\n这两个地孔连接到\n同一片底层地铜。\n\n没有模拟平面电流。",frame("document.querySelectorAll('#branches button')[3].click()",3.5)
    yield "试试温度交互","25 °C 时，分压约 1.65 V。\n改变温度和设定值，\n观察指示灯与串口。\n\n理想模型，未接实板。",frame("showPanel('simulate')",3)
    for t in (19,32):
        yield "试试温度交互","偏冷显示蓝色，\n偏热显示红色。\n\n下方为串口文本预览。",frame(f"$('temperature').value={t};$('temperature').oninput()",2)
    yield "传感器开路","模拟 RT1 开路，\nADC 满量程。\n串口提示 FAULT，\n红蓝同时亮。",frame("$('sensor').value='open';$('sensor').onchange()",3.5)
    yield "核对焊盘","USB-C 焊盘长 1.20 mm，\n图纸推荐 1.60 mm。\n\n白色虚线是推荐图。\n按外壳槽心对齐。",frame("selectCase(0,'R1');$('alert').querySelector('button').click()",5)
    yield "对比修订","同一比例下对照两版。\nR2 加长端子焊盘，\n缩小外壳槽宽。\n\n四个位号，24 个焊盘\n与标称图一致。",frame("compareRevisions()",5)
    yield "核对物料","LED 的焊盘尺寸也有\n差异。按 3.3 V、560 Ω\n复核限流预算与焊端覆盖。",frame("document.querySelectorAll('#targets button')[1].click()",4.5)
    yield "复查工程","临时副本重铺后，\n两份 DRC 均为空，\n飞线为零。\n\n尺寸与电容预算\n与设计侧记录一致。",frame("selectCase(0);document.querySelectorAll('#detail details')[3].open=true",5)


def export(page,output,font):
    with tempfile.TemporaryDirectory(prefix="Pulse-record-") as folder:
        chapter,previous,lines = 0,None,[]
        fonts = {n:ImageFont.truetype(str(font),n) for n in (18,21,24,31,43)}
        for i,(title,desc,(shot,seconds)) in enumerate(scenes(page)):
            if title!=previous:
                chapter += 1
                previous=title
            canvas=Image.new("RGB",(1920,1080),"#092a2c")
            canvas.paste(shot,(414,30))
            pen=ImageDraw.Draw(canvas)
            pen.text((42,54),"BoardCraft",font=fonts[43],fill="#fafefa")
            pen.text((45,119),"PULSE    /    R2",font=fonts[21],fill="#78e4bf")
            pen.line((46,189,365,189),fill="#366460",width=2)
            pen.text((45,315),f"{chapter:02d}",font=fonts[31],fill="#78e4bf")
            pen.text((42,380),title,font=fonts[43],fill="white")
            pen.multiline_text((46,490),desc,font=fonts[24],spacing=18,fill="#d0ebe1")
            pen.text((45,949),"离线评审页操作回放",font=fonts[21],fill="#78e4bf")
            pen.text((45,993),"review / index.html",font=fonts[18],fill="#acc5bd")
            path = Path(folder)/f"{i:02d}.png"
            canvas.save(path)
            lines.extend(["file "+path.name, f"duration {seconds}"])
        lines.append("file "+path.name)
        (Path(folder)/"frames.txt").write_text("\n".join(lines)+"\n",encoding="ascii")
        subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-f","concat","-i","frames.txt",
                        "-vf","fps=12,format=yuv420p","-c:v","libx264","-threads","3",
                        "-crf","16","-preset","veryfast","-movflags","+faststart",str(output.resolve())],
                       cwd=folder,check=True,timeout=180)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser",default=shutil.which("google-chrome") or shutil.which("chromium") or
                        str(Path(os.getenv("ProgramFiles","."))/"Google/Chrome/Application/chrome.exe"))
    parser.add_argument("--font",type=Path,default=Path("C:/Windows/Fonts/msyh.ttc"))
    parser.add_argument("--out",type=Path,help="New MP4 destination. Omit for browser checks only.")
    args=parser.parse_args()
    require((ROOT/"review/data.js").read_text(encoding="utf-8")==build(),"Rebuild index first")
    with browser(args.browser) as page:
        smoke(page)
        if args.out:
            export(page,args.out,args.font)
