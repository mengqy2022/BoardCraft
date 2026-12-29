"""诊断：从 EDA 直接取 Gerber zip 的 base64 并宿主侧落盘。"""
import base64
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CLI = Path("E:/Software/lceda-pro/lceda-pro.exe")
ENV = dict(os.environ, PATH=str(CLI.parent) + os.pathsep + os.environ["PATH"],
           LCEDA_PRO_CLI=str(CLI), PYTHONPATH="E:/Temp/BoardCraftGeometry")


def call(*args, timeout=125):
    p = subprocess.run([str(CLI), *map(str, args)], cwd=ROOT, env=ENV,
                       capture_output=True, encoding="utf-8", errors="replace", timeout=timeout)
    rows = [l for l in p.stdout.splitlines() if l.strip().startswith('{"ok"')]
    return json.loads(rows[-1]), p


project = ROOT / "A" / "BoardCraft_F_Pulse_R2.eprj3"
env, _ = call("open", "--path", project, "--headless", "true")
sid = env["value"]["sessionId"]
try:
    act, _ = call("invoke", "--session", sid, "--code-file", ROOT / "scripts/activate.js",
                  "--timeout", "60000")
    print("activate", json.dumps(act.get("value"), ensure_ascii=False)[:200], flush=True)
    env, _ = call("invoke", "--session", sid, "--code-file", ROOT / "scripts/eda_gerber.js",
                  "--timeout", "105000")
    v = env.get("value")
    if not isinstance(v, dict) or "data" not in v:
        print("GERBER FAILED", json.dumps(env, ensure_ascii=False)[:600], flush=True)
    else:
        raw = base64.b64decode(v["data"])
        out = ROOT / "probe-bottom.GBL"
        out.write_bytes(raw)
        print("GERBER OK", dict(name=v.get("name"), size=v.get("size"), mime=v.get("mime"),
                               decoded=len(raw), head=raw[:4].hex(), path=str(out)), flush=True)
finally:
    print("close", json.dumps(call("session", "close", "--session", sid, "--destroy")[0],
                             ensure_ascii=False)[:200], flush=True)
