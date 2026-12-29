"""P0-Pulse-R2-BLUE 证据一键重放包。

用途：让任何第二方用一条命令复放全部设计侧离线门禁、
26 个 artifacts 新鲜度、关键证据 SHA 与设计侧边界断言。只读，不写工作区、
不跑 EDA、不测几何、不含成品资料或样件实测，也不等于组织意义独立复核。

用法（必须用带 shapely 的解释器，见 REPLAY_GUIDE.md）：
  "D:/software/FreeCAD 1.1/bin/python.exe" -B replay_all.py
"""
import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCHEMA = "pulse-replay-pack-v1"


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def paths(root):
    p = {}
    p["root"] = Path(root).resolve()
    r = p["root"]
    p["stage_dir"] = r / "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09"
    p["stage"] = p["stage_dir"] / "PCB_STAGE_FINAL.json"
    p["review"] = p["stage_dir"] / "evidence/engineering-review.json"
    p["pcb"] = p["stage_dir"] / "pcb/PCB1.epcb2"
    p["closure_dir"] = r / "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure"
    p["contract"] = p["closure_dir"] / "preflight_closure.json"
    p["batch1"] = r / "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs"
    p["tools"] = r / "contest/BoardCraft/tools"
    p["eng"] = r / "engineering/tools"
    p["preflight"] = r / "contest/BoardCraft/examples/F_Pulse_R2/evidence/preflight.json"
    p["equivalence_v2"] = p["stage_dir"] / "evidence/equivalence-v2.json"
    p["curves"] = p["batch1"] / "c1b_official_curves.json"
    p["manifest"] = p["batch1"] / "batch1_inputs_manifest.json"
    p["guide"] = p["batch1"] / "inbox/ATTESTATION_GUIDE.md"
    return p


def gate_specs(p):
    py = [sys.executable, "-B"]
    t, e = str(p["tools"]), str(p["eng"])
    return [
        {"id": "rule_gate", "cmd": py + [e + "/check_pcb_rule_gate.py"], "expect": 0},
        {"id": "v07_stage_final", "cmd": py + [e + "/check_pcb_stage.py", str(p["stage"]),
                                               "--pcb", str(p["pcb"]), "--stage", "final"], "expect": 0},
        {"id": "v09_review_gate", "cmd": py + [t + "/check_v09_review.py", str(p["review"]),
                                               "--stage", str(p["stage"])], "expect": 0},
        {"id": "quality_check", "cmd": py + [t + "/quality.py", "--check"], "expect": 0},
        {"id": "electrical_check", "cmd": py + [t + "/electrical.py", "--check"], "expect": 0},
    ]


def check_artifacts(p):
    """artifacts 的 path 相对阶段记录目录，逐项实测 SHA。"""
    d = load(p["stage"])
    out, errors = [], []
    for name, a in d.get("artifacts", {}).items():
        f = p["stage_dir"] / a["path"]
        if not f.is_file():
            errors.append(f"artifact {name}: missing {a['path']}")
            out.append({"name": name, "path": a["path"], "status": "missing"})
            continue
        got = digest(f)
        ok = got == a["sha256"]
        if not ok:
            errors.append(f"artifact {name}: sha_mismatch {a['path']}")
        out.append({"name": name, "path": a["path"], "sha256": got,
                    "status": "ok" if ok else "sha_mismatch"})
    return out, errors


def check_evidence(p):
    keys = ["stage", "review", "pcb", "equivalence_v2", "curves", "manifest", "guide", "preflight"]
    out, errors = {}, []
    for k in keys:
        f = p[k]
        if not f.is_file():
            errors.append(f"evidence {k}: missing {f}")
            out[k] = None
        else:
            out[k] = digest(f)
    return out, errors


def check_hold(p, gate_results):
    """设计侧边界断言：不填生产放行标志或有效容量，不声称成品资料门禁。"""
    errors = []
    pf = load(p["preflight"])
    for k in ("production_release", "hardware_tested"):
        if pf.get(k) is not False:
            errors.append(f"hold_violation: {k} must be false")
    if pf.get("status") != "needs_review":
        errors.append("hold_violation: status must be needs_review")
    for c in pf.get("capacitors", []):
        if c.get("effective_uf") is not None:
            errors.append(f"hold_violation: effective_uf filled for {c.get('ref')}")
    return {"production_release": pf.get("production_release"),
            "hardware_tested": pf.get("hardware_tested"),
            "status": pf.get("status")}, errors


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(HERE.parents[2]))
    ap.add_argument("--out", default=str(HERE / "replay_result.json"))
    a = ap.parse_args()
    p = paths(a.root)
    result = {
        "schema": SCHEMA,
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "root": str(p["root"]),
        "python": sys.version.split()[0],
        "scope": "read-only replay of design-side offline gates, artifact freshness and boundary assertions; "
                 "not EDA, geometry measurement, prototype/simulation/compliance proof, or "
                 "organizationally independent review",
        "checks": [], "errors": [],
    }
    arts, e1 = check_artifacts(p)
    ev, e2 = check_evidence(p)
    result["artifacts"] = arts
    result["evidence_sha256"] = ev
    result["errors"].extend(e1 + e2)
    result["checks"].append({"id": "artifact_freshness", "count": len(arts),
                             "passed": len([x for x in arts if x["status"] == "ok"]),
                             "status": "PASS" if not e1 else "FAIL"})
    result["checks"].append({"id": "evidence_presence", "count": len(ev),
                             "status": "PASS" if not e2 else "FAIL"})

    gates = []
    for s in gate_specs(p):
        proc = subprocess.run(s["cmd"], capture_output=True, text=True, cwd=str(p["root"]))
        g = {"id": s["id"], "command": " ".join(s["cmd"][2:]), "expect": s["expect"],
             "exit": proc.returncode, "status": "PASS" if proc.returncode == s["expect"] else "FAIL",
             "tail": (proc.stdout + proc.stderr).strip()[-300:]}
        gates.append(g)
        if g["status"] == "FAIL":
            result["errors"].append(f"gate {s['id']}: exit {g['exit']} != {s['expect']}")
    result["gates"] = gates

    hold, e3 = check_hold(p, gates)
    result["hold"] = hold
    result["errors"].extend(e3)
    result["checks"].append({"id": "design_boundary", "status": "PASS" if not e3 else "FAIL", "detail": hold})
    result["verdict"] = "PASS_REPLAY_ONLY" if not result["errors"] else "FAIL"
    Path(a.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"replay {result['verdict']}: {len(arts)} artifacts, {len(ev)} evidence, "
          f"{len(gates)} gates, hold={'OK' if not e3 else 'VIOLATED'}")
    for g in gates:
        print(f"  {g['status']:4} {g['id']:32} exit={g['exit']} expect={g['expect']}")
    for e in result["errors"]:
        print("  ERROR", e)
    return 0 if not result["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
