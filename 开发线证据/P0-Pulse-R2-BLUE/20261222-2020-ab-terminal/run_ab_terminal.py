"""P0.3 task-10 A/B terminal replay under the sealed first-pass contract.

串行跑两侧，每侧只开一个 headless 会话，避免多会话互相干扰；历史目录只读，
全部产物落在本脚本所在的新目录。任何一步失败即停，已开会话在 finally 里销毁。
"""
import json
import os
import shutil
import subprocess
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WS = Path("D:/workplace/workplace_Embedded")
TOOLS = WS / "contest/BoardCraft/tools"
HIST = WS / "runs/P0-Pulse-R2-BLUE/20261222-0915-r2"
CLI = Path("E:/Software/lceda-pro/lceda-pro.exe")
PY = "D:/software/Programming/python.exe"
ENV = dict(os.environ, PATH=str(CLI.parent) + os.pathsep + os.environ["PATH"],
           LCEDA_PRO_CLI=str(CLI), PYTHONPATH="E:/Temp/BoardCraftGeometry",
           PYTHONIOENCODING="utf-8")
FILES = ["BoardCraft_F_Pulse_R2.eprj3", "sch/Main/Main.ecfg",
         "sch/Main/P1.esch2", "pcb/PCB1.epcb2"]
EXPECT_PCB = {"A": "0f8c4bad9c519a612842b228fad285f27bf674b745989baa38eef0c18ac05d70",
              "B": "3961f7fcf52092dd1c5297f27a12650ede994fd3e2b1df7f83532836ec391ec5"}
CAP = ROOT / "captures"
SCRIPTS = ROOT / "scripts"
active = set()
steps = []


class TerminalError(Exception):
    pass


def need(ok, message):
    if not ok:
        raise TerminalError(message)


def sha(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def record(step, **kw):
    steps.append(dict(step=step, **kw))
    print("[OK]", step, json.dumps(kw, ensure_ascii=False)[:220], flush=True)


def run(args, timeout=125, cwd=None):
    return subprocess.run([str(a) for a in args], cwd=cwd or ROOT, env=ENV,
                          capture_output=True, encoding="utf-8", errors="replace",
                          timeout=timeout)


def cli(*args, capture=None, timeout=125):
    p = run([CLI, *args], timeout=timeout)
    out = p.stdout
    if capture:
        Path(capture).write_text(out, encoding="utf-8")
    rows = [ln for ln in out.splitlines() if ln.strip().startswith('{"ok"')]
    need(rows, "missing CLI envelope: " + " ".join(map(str, args))[:120])
    env = json.loads(rows[-1])
    need(env.get("ok") is True, "CLI ok=false: " + str(env.get("error"))[:240])
    need(p.returncode == 0, "CLI nonzero exit: " + " ".join(map(str, args))[:120])
    return env.get("value"), p


def py(script, *args, timeout=300):
    p = run([PY, "-B", str(TOOLS / script), *args], cwd=TOOLS, timeout=timeout)
    need(p.returncode == 0, script + " failed: " + (p.stderr or p.stdout)[-400:])
    return p.stdout


def open_session(project, tag):
    v, _ = cli("open", "--path", str(project), "--headless", "true",
               capture=CAP / (tag + ".json"))
    need(isinstance(v, dict) and isinstance(v.get("sessionId"), str), "no sessionId")
    active.add(v["sessionId"])
    record(tag, sessionId=v["sessionId"])
    # 文档 API 需约 3 秒才就绪，先轮询并激活原理图页与 PCB
    a = invoke(v["sessionId"], "activate.js", tag + "_activate")
    need(a.get("pcb_uuid"), "document activation returned no PCB uuid")
    return v["sessionId"]


def close(sid):
    cli("session", "close", "--session", sid, "--destroy",
        capture=CAP / ("close-" + sid[:8] + ".json"))
    active.discard(sid)
    record("close " + sid[:8], destroyed=True)


def invoke(sid, js, tag, args=None, timeout=105000):
    cmd = ["invoke", "--session", sid, "--code-file", str(SCRIPTS / js),
           "--timeout", str(timeout)]
    if args:
        cmd += ["--args", json.dumps(args)]
    v, _ = cli(*cmd, capture=CAP / (tag + ".json"), timeout=125)
    need(isinstance(v, dict) and v.get("ok") is True, tag + " value.ok not true")
    return v


def prepare():
    for side, src, pcb_src in [("A", HIST / "A_original", HIST / "A_original/pcb/PCB1.epcb2"),
                               ("B", HIST / "B_c26", HIST / "B_new_pcb.epcb2")]:
        dst = ROOT / side
        # 幂等重跑：从历史源重新覆盖副本，回到链路起点（只写本轮副本，不动历史）
        for rel in FILES:
            d = dst / rel
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src / rel, d)
        # B 起点必须是加泪滴前的候选 26，否则 seal 会把旧首检洗白成当前字节
        shutil.copyfile(pcb_src, dst / "pcb/PCB1.epcb2")
        need(sha(dst / "pcb/PCB1.epcb2") == EXPECT_PCB[side], side + " PCB identity changed")
        record("prepare " + side, pcb_sha256=EXPECT_PCB[side], project=str(src))
    need((ROOT / "scripts/eda_first_pass.js").is_file(), "missing EDA scripts")


def side_flow(side):
    d = ROOT / side
    pcb = d / "pcb/PCB1.epcb2"
    project = d / "BoardCraft_F_Pulse_R2.eprj3"
    result = {}

    v, _ = cli("format", "validate", "--file", str(pcb),
               capture=CAP / (side + "_format.json"))
    summary = v.get("summary") if isinstance(v, dict) else None
    need(isinstance(v, dict) and v.get("ok") is True and isinstance(summary, dict),
         side + " format validate failed")
    need(summary.get("error") == 0 and summary.get("warning") == 0, side + " format counts nonzero")
    record(side + " format", error=0, warning=0)

    # CLI 首检内的 rebuildAllCopperRegions() 会经目录工程同步改写副本 PCB，
    # 字节变了但聚合 counts 不变。冻结打开时的字节作为 seal/bind/rebuild 的唯一输入。
    snap = ROOT / (side + "_first_pass_input.epcb2")
    shutil.copyfile(pcb, snap)
    need(sha(snap) == EXPECT_PCB[side], side + " snapshot mismatch")
    record(side + " input snapshot", pcb_sha256=sha(snap))

    # 首检：CLI 打开的必须是加泪滴前的确切字节
    sid = open_session(project, side + "_open1")
    fp = invoke(sid, "eda_first_pass.js", side + "_first_pass_raw")
    need(fp.get("drc") == [] and fp.get("rat", {}).get("total") == 0,
         side + " first pass DRC/ratlines not clean")
    need(fp.get("counts", {}).get("lines") is not None, side + " first pass counts missing")
    result["first_pass"] = dict(uuid=fp["pcb_uuid"], counts=fp["counts"],
                                rat=fp["rat"], drc_len=len(fp["drc"]))
    record(side + " first pass", **result["first_pass"])
    close(sid)

    sealed = ROOT / (side + "_sealed.json")
    out = py("first_pass_probe.py", snap, CAP / (side + "_first_pass_raw.json"),
             "--out", sealed)
    seal = json.loads(out)
    need(seal["pcb_sha256"] == EXPECT_PCB[side], side + " sealed digest mismatch")
    bound = ROOT / (side + "_bound.json")
    out = py("blue_teardrop_rebuild.py", "bind", snap, sealed, project, "--out", bound)
    b = json.loads(out)
    need(b["schema"] == "p03-first-pass-v1" and b["pcb_sha256"] == EXPECT_PCB[side],
         side + " bound record mismatch")
    record(side + " seal+bind", pcb_sha256=b["pcb_sha256"], stage=b["stage"])

    if side == "B":
        rebuilt = ROOT / "B_teardrops.epcb2"
        if rebuilt.exists():
            rebuilt.unlink()
        out = py("blue_teardrop_rebuild.py", "rebuild", snap,
                 "--first-pass", bound, "--out", rebuilt)
        r = json.loads(out)
        need(r["added"] == 5 and r["by_net"].get("BLUE") == 5,
             "B teardrop rebuild unexpected: " + json.dumps(r))
        shutil.copyfile(rebuilt, pcb)
        record("B teardrops", added=r["added"], by_net=r["by_net"],
               pcb_sha256_after=sha(pcb))

    # 重铺 + 保存，会话重新打开以加载泪滴后的副本
    sid = open_session(project, side + "_open2")
    fin = invoke(sid, "eda_final.js", side + "_final")
    need(fin.get("drc") == [] and fin.get("rat", {}).get("total") == 0,
         side + " final DRC/ratlines not clean")
    result["final"] = dict(saved=fin.get("saved"), drc_len=len(fin["drc"]),
                           rat=fin["rat"], counts=fin["counts"])
    record(side + " final(rebuild+save)", **result["final"])
    close(sid)

    # 关闭重开后的终检 + Gerber 包
    sid = open_session(project, side + "_open3")
    gbl = ROOT / (side + "-bottom.GBL")
    if gbl.exists():
        gbl.unlink()
    re = invoke(sid, "eda_reopen_check.js", side + "_reopen",
                args={"gerberPath": str(gbl).replace("\\", "/")})
    need(re.get("sch_drc") == [] and re.get("pcb_drc") == [] and re.get("rat", {}).get("total") == 0,
         side + " reopened DRC/ratlines not clean")
    need(re.get("pins_match") is True and re.get("sch_pin_count") == 140
         and re.get("pcb_pin_count") == 140, side + " 140-pin netlist mismatch")
    # sys_FileSystem.saveFile 在本环境不落盘，改为取 EDA 导出 zip 的 base64 由宿主侧写入
    gv = invoke(sid, "eda_gerber.js", side + "_gerber")
    import base64
    raw = base64.b64decode(gv["data"])
    need(raw[:2] == b"PK" and len(raw) > 1000, side + " gerber payload is not a zip")
    gbl.write_bytes(raw)
    record(side + " gerber export", bytes=len(raw), sha256=sha(gbl),
           eda_reported=re.get("gerber"))
    result["reopen"] = dict(sch_pin=re["sch_pin_count"], pcb_pin=re["pcb_pin_count"],
                            pins_match=re["pins_match"], rat=re["rat"],
                            counts=re["counts"], gerber_bytes=len(raw))
    record(side + " reopen final", **result["reopen"])
    close(sid)

    gr = ROOT / ("gerber_consistency_" + side + ".json")
    py("gerber_consistency.py", pcb, gbl, "--out", gr)
    g = json.loads(gr.read_text(encoding="utf-8"))
    need(g["pass_gate"] is True, side + " gerber consistency failed: " + str(g.get("failures")))
    result["gerber"] = dict(pass_gate=g["pass_gate"], failures=g.get("failures"),
                            pending=g.get("pending"), via_count=g["via_count"],
                            bottom_lines=g["bottom_lines"],
                            gerber_track_segments=g.get("gerber_track_segments"),
                            gerber_via_flashes=g.get("gerber_via_flashes"),
                            pcb_sha256=g["pcb_sha256"], gerber_sha256=g["gerber_sha256"])
    record(side + " gerber consistency", **result["gerber"])
    return result


def main():
    verdict = dict(task="P0.3-Pulse-R2-BLUE", run_id=ROOT.name,
                   command=sys.argv[0], utc=datetime.now(timezone.utc).isoformat(),
                   cli=str(CLI), overall="RUNNING", steps=[], sides={})
    try:
        v, _ = cli("doctor")
        need(v.get("connected") is True, "CLI bridge not connected (user must open client)")
        record("doctor", connected=v["connected"], versionMatch=v.get("versionMatch"))
        prepare()
        for side in ("A", "B"):
            verdict["sides"][side] = side_flow(side)
        verdict["overall"] = "PASS"
    except Exception as e:
        verdict["overall"] = "BLOCKED"
        verdict["error"] = str(e)[:600]
        verdict["traceback"] = traceback.format_exc()[-2500:]
        print("[BLOCKED]", e, flush=True)
    finally:
        for sid in list(active):
            try:
                close(sid)
            except Exception as e:
                print("[WARN] close failed", sid, e, flush=True)
        verdict["steps"] = steps
        (ROOT / "verdict.json").write_text(
            json.dumps(verdict, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("VERDICT", verdict["overall"], flush=True)
    return 0 if verdict["overall"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
