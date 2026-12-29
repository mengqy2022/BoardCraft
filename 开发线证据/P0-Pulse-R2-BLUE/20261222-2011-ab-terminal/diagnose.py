"""一次性诊断：headless 会话刚打开时各文档 API 的返回结构与就绪时序。"""
import json
import os
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CLI = Path("E:/Software/lceda-pro/lceda-pro.exe")
ENV = dict(os.environ, PATH=str(CLI.parent) + os.pathsep + os.environ["PATH"],
           LCEDA_PRO_CLI=str(CLI), PYTHONPATH="E:/Temp/BoardCraftGeometry")
DIAG = ROOT / "scripts" / "diag_api.js"
DIAG.write_text("""const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const out={};
for(const [k,f] of [
 ['pcbs',()=>eda.dmt_Pcb.getAllPcbsInfo()],
 ['schPages',()=>eda.dmt_Schematic.getAllSchematicPagesInfo()],
 ['schs',()=>eda.dmt_Schematic.getAllSchematicsInfo()]]){
 try{const v=await f(); out[k]=v===undefined?'UNDEFINED':JSON.parse(JSON.stringify(v));}
 catch(e){out[k]='ERR '+String(e);}
}
return out;
""", encoding="utf-8")


def call(*args, timeout=125):
    p = subprocess.run([str(CLI), *map(str, args)], cwd=ROOT, env=ENV,
                       capture_output=True, encoding="utf-8", errors="replace", timeout=timeout)
    rows = [l for l in p.stdout.splitlines() if l.strip().startswith('{"ok"')]
    return json.loads(rows[-1]) if rows else {"raw": p.stdout[-500:]}, p


project = ROOT / "A" / "BoardCraft_F_Pulse_R2.eprj3"
env, _ = call("open", "--path", project, "--headless", "true")
sid = env["value"]["sessionId"]
print("session", sid, flush=True)
try:
    for wait in (0, 3):
        if wait:
            time.sleep(wait)
        env, _ = call("invoke", "--session", sid, "--code-file", DIAG, "--timeout", "60000")
        print("after wait", wait, json.dumps(env, ensure_ascii=False)[:1800], flush=True)
finally:
    print("close", json.dumps(call("session", "close", "--session", sid, "--destroy")[0], ensure_ascii=False)[:300], flush=True)
