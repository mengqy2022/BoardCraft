"""主线合入登记收敛：字节级、只同步"实测 SHA 绑定"，不改判据状态/attestation/内容。

在 sync_registrations.py（57 处 PCB SHA 绑定 + 脚本常量）之后运行：
  1. 原理图内嵌封装同步后的 sch SHA 绑定同步（19 个活跃登记文件）
  2. preflight_closure.json 的 binding 与 groups 证据 sha256 实测同步
  3. stage-final.json / PCB_STAGE_FINAL.json 的 artifacts sha256 实测同步
  4. 输出前后 SHA 报告，供后续活跃基线常量同步使用

用法：python -B finish_mainline_merge.py [--verify-only|--apply]
"""
import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BC = ROOT / "contest/BoardCraft"
BACKUP = HERE / "backup/pre-finish"

OLD_SCH = "eac3083389fcfe614f90da6cde222a03fdcf62d532736129f43a6b3d9d66bf13"
NEW_SCH = "9313c6a60c771796dd1d43978d4d219b41c40cd088a64fd5b6eb256ef3fb0e48"

EV = "contest/BoardCraft/examples/F_Pulse_R2/evidence"
EVC = "contest/BoardCraft/evidence"
STAGE = "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09"
CLOSURE = "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure"

# 活跃登记里绑定旧 sch SHA 的文件（历史结果/展示页/backup 不在内）
SCH_FILES = [
    f"{EVC}/electrical-suite-cli.json",
    f"{EVC}/electrical-suite.json",
    f"{EVC}/quality-cli.json",
    f"{EVC}/quality.json",
    f"{EVC}/electrical-planes/BoardCraft_F_Pulse_R2.json",
    f"{EV}/inventory.json",
    f"{EV}/live-cli.json",
    f"{EV}/project-gate.json",
    f"{EV}/reopened.json",
    f"{EV}/stage-final.json",
    f"{EV}/stage-layout.json",
    f"{EV}/layout/inventory.json",
    "contest/BoardCraft/handoff/workbuddy-same-project/baseline.json",
    "contest/BoardCraft/handoff/workbuddy-same-project/control.json",
    "contest/BoardCraft/review/electrical-suite.html",
    "contest/BoardCraft/review/lab-data.js",
    "contest/BoardCraft/review/quality.html",
    "engineering/notes/workbuddy-p03/cli-profile.json",
]

BASES = (ROOT, BC)
ARTIFACT_DOCS = [
    (f"{EV}/stage-final.json", ROOT / f"{EV}"),
    (f"{STAGE}/PCB_STAGE_FINAL.json", ROOT / STAGE),
]
CONTRACT = ROOT / f"{CLOSURE}/preflight_closure.json"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def measured(rel):
    for base in BASES:
        p = base / rel
        if p.is_file():
            return p, sha(p.read_bytes())
    return None, None


def backup(rel):
    dst = BACKUP / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        shutil.copy2(ROOT / rel, dst)


def byte_replace(rel, pairs, apply):
    """pairs: list of (old, new, expected_count). Byte-level, line endings preserved."""
    p = ROOT / rel
    raw = p.read_bytes()
    out = raw
    for old, new, cnt in pairs:
        n = out.count(old.encode())
        if n != cnt:
            raise SystemExit(f"ABORT {rel}: expected {cnt} occurrences of {old[:12]}, got {n}")
        out = out.replace(old.encode(), new.encode())
    if apply and out != raw:
        backup(rel)
        p.write_bytes(out)
    return sha(raw), sha(out), out != raw


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--verify-only", action="store_true")
    g.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    rep = {"schema": "mainline-slot-060-merge-finish/1",
           "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "mode": "verify-only" if a.verify_only else "apply",
           "old_sch_sha256": OLD_SCH, "new_sch_sha256": NEW_SCH,
           "actions": [], "new_sha256": {}}

    # 1. sch SHA 绑定同步
    for rel in SCH_FILES:
        p = ROOT / rel
        raw = p.read_bytes()
        nold, nnew = raw.count(OLD_SCH.encode()), raw.count(NEW_SCH.encode())
        state = "pending" if nold == 1 and nnew == 0 else \
                "already_synced" if nold == 0 and nnew == 1 else "unexpected"
        if state == "unexpected":
            raise SystemExit(f"ABORT {rel}: old={nold} new={nnew}")
        if a.apply and state == "pending":
            backup(rel)
            p.write_bytes(raw.replace(OLD_SCH.encode(), NEW_SCH.encode()))
        rep["actions"].append({"step": "sch_binding", "path": rel, "state": state,
                               "sha256_before": sha(raw),
                               "sha256_after": sha((ROOT / rel).read_bytes())})
    rep["new_sha256"]["sch"] = NEW_SCH

    # 2. 契约证据绑定（只改 sha256 字段值，不动 status / attestation / 文本）
    craw = CONTRACT.read_bytes()
    cd = json.loads(craw.decode("utf-8-sig"))
    refs = []
    for key, v in cd.get("binding", {}).items():
        if isinstance(v, dict) and "path" in v and "sha256" in v:
            refs.append((f"binding.{key}", v["path"], v["sha256"]))
    for gname, grp in cd.get("groups", {}).items():
        for crit in grp.get("criteria", []):
            for i, e in enumerate(crit.get("evidence", [])):
                if isinstance(e, dict) and "path" in e and "sha256" in e:
                    refs.append((f"{gname}/{crit.get('id')}.evidence[{i}]", e["path"], e["sha256"]))
    pairs = []
    stale = []
    for label, rel, old in refs:
        f, got = measured(rel)
        if got is None:
            raise SystemExit(f"ABORT contract evidence missing: {label} {rel}")
        if got != old:
            stale.append((label, rel, old[:12], got[:12]))
            pairs.append((old, got, craw.count(old.encode())))
    # 同一 old SHA 可能多处引用，合并去重（保留最大出现次数）
    merged = {}
    for old, new, cnt in pairs:
        merged[old] = (new, max(cnt, merged.get(old, (None, 0))[1]))
    pairs = [(o, n, c) for o, (n, c) in merged.items()]
    before, after, changed = byte_replace(f"{CLOSURE}/preflight_closure.json",
                                          [(o, n, craw.count(o.encode())) for o, n, _ in pairs],
                                          a.apply)
    rep["actions"].append({"step": "contract_bindings", "path": f"{CLOSURE}/preflight_closure.json",
                           "stale_references": stale, "replacements": len(pairs),
                           "sha256_before": before, "sha256_after": after, "changed": changed})
    rep["new_sha256"]["preflight_closure"] = after

    # 3. artifacts 实测同步（stage-final / PCB_STAGE_FINAL）
    for rel, base in ARTIFACT_DOCS:
        p = ROOT / rel
        raw = p.read_bytes()
        d = json.loads(raw.decode("utf-8-sig"))
        pairs, drift = [], []
        for k, v in d.get("artifacts", {}).items():
            f = base / v["path"]
            got = sha(f.read_bytes()) if f.is_file() else None
            if got != v["sha256"]:
                drift.append((k, v["path"], v["sha256"][:12], got[:12] if got else "MISSING"))
                if got:
                    pairs.append((v["sha256"], got, raw.count(v["sha256"].encode())))
        pairs = list({o: (n, c) for o, n, c in pairs}.items())
        pairs = [(o, n, c) for o, (n, c) in pairs]
        b, af, ch = byte_replace(rel, pairs, a.apply)
        rep["actions"].append({"step": "artifacts", "path": rel, "drift": drift,
                               "replacements": len(pairs), "sha256_before": b,
                               "sha256_after": af, "changed": ch})
        rep["new_sha256"]["stage-final" if "stage-final.json" in rel else "PCB_STAGE_FINAL"] = af

    # 4. 关键文件实测 SHA 快照（供基线常量同步）
    keys = {
        "preflight": f"{EV}/preflight.json",
        "geometry": f"{EV}/geometry.json",
        "patterns": f"{EV}/patterns.json",
        "gate": f"{EV}/gate.json",
        "inventory": f"{EV}/inventory.json",
        "cam": f"{EV}/cam.json",
        "copper": f"{EV}/copper.json",
        "rules": f"{EV}/rules.json",
        "reopened": f"{EV}/reopened.json",
        "stage_layout": f"{EV}/stage-layout.json",
        "offline_recheck": f"{CLOSURE}/offline_recheck.json",
        "stage_a_geometry": "runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.json",
        "stage_c_plan": "runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/stage_c_plan.json",
        "equivalence_v2": f"{STAGE}/evidence/equivalence-v2.json",
        "engineering_review": f"{STAGE}/evidence/engineering-review.json",
        "pcb_A": "contest/BoardCraft/examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2",
        "pcb_B": f"{STAGE}/pcb/PCB1.epcb2",
        "profile": "contest/BoardCraft/profiles/pulse-land-patterns.json",
    }
    for k, rel in keys.items():
        rep["new_sha256"][k] = sha((ROOT / rel).read_bytes())

    (HERE / "merge_finish.json").write_text(
        json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    cnt = sum(len(x.get("replacements", [x]) if isinstance(x.get("replacements"), list)
                  else [x]) for x in [])
    print("mode", rep["mode"])
    for x in rep["actions"]:
        print(" ", x["step"], x["path"].split("/")[-1],
              "drift/refs", len(x.get("drift", x.get("stale_references", []))),
              "replacements", x.get("replacements", len(x.get("state", "")) and 1 or 0),
              "changed", x.get("changed", x.get("state", "")))
    print("=== new SHA snapshot ===")
    for k, v in rep["new_sha256"].items():
        print(" ", k, v[:16])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
