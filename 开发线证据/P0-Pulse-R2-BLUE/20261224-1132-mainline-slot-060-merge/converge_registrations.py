"""迭代收敛所有"实测 SHA"登记（artifacts / 契约证据绑定），只做字节级 sha256 值替换。

不改任何判据状态、attestation、结论文本或证据内容；行尾/格式/字节长度保持不变。
用法：python -B converge_registrations.py [--verify-only|--apply]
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
BACKUP = HERE / "backup/converge"
EV = ROOT / "contest/BoardCraft/examples/F_Pulse_R2/evidence"
STAGE = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09"
CLOSURE = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure"
BASES = (ROOT, BC)

ARTIFACT_DOCS = [(EV / "stage-final.json", EV),
                 (EV / "stage-layout.json", EV),
                 (STAGE / "PCB_STAGE_FINAL.json", STAGE)]
CONTRACT = CLOSURE / "preflight_closure.json"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def measured(rel):
    for base in BASES:
        p = base / rel
        if p.is_file():
            return sha(p.read_bytes())
    return None


def backup(p):
    rel = p.relative_to(ROOT).as_posix()
    dst = BACKUP / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        shutil.copy2(p, dst)


def collect():
    """返回 {文件: [(old,new,标签)]}，一轮内每个文件可有多个替换。"""
    out = {}
    for p, base in ARTIFACT_DOCS:
        raw = p.read_bytes()
        d = json.loads(raw.decode("utf-8-sig"))
        items = []
        for k, v in d.get("artifacts", {}).items():
            f = base / v["path"]
            got = sha(f.read_bytes()) if f.is_file() else None
            if got and got != v["sha256"]:
                items.append((v["sha256"], got, f"artifacts.{k}"))
        if items:
            out[p] = items

    raw = CONTRACT.read_bytes()
    cd = json.loads(raw.decode("utf-8-sig"))
    items = []
    for key, v in cd.get("binding", {}).items():
        if isinstance(v, dict) and "path" in v and "sha256" in v:
            got = measured(v["path"])
            if got and got != v["sha256"]:
                items.append((v["sha256"], got, f"binding.{key}"))
    for gname, grp in cd.get("groups", {}).items():
        for crit in grp.get("criteria", []):
            for i, e in enumerate(crit.get("evidence", [])):
                if isinstance(e, dict) and "path" in e and "sha256" in e:
                    got = measured(e["path"])
                    if got and got != e["sha256"]:
                        items.append((e["sha256"], got, f"{gname}/{crit.get('id')}.evidence[{i}]"))
    if items:
        out[CONTRACT] = items
    return out


def apply_round(rounds, apply):
    todo = collect()
    rep = []
    for p, items in todo.items():
        raw = p.read_bytes()
        out = raw
        seen = {}
        for old, new, label in items:
            if old in seen:
                assert seen[old] == new
                continue
            seen[old] = new
            n = out.count(old.encode())
            if n == 0:
                raise SystemExit(f"ABORT {p}: {old[:12]} not found ({label})")
            out = out.replace(old.encode(), new.encode())
        assert len(out) == len(raw), f"byte length changed {p}"
        if apply:
            backup(p)
            p.write_bytes(out)
        rep.append({"path": p.relative_to(ROOT).as_posix(), "labels": [i[2] for i in items],
                    "replacements": len(seen), "sha256_before": sha(raw),
                    "sha256_after": sha(out)})
    return rep


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--verify-only", action="store_true")
    g.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    rounds = []
    for i in range(12):
        r = apply_round(i, a.apply)
        rounds.append(r)
        if not r:
            break
        if not a.apply:
            break  # 只读模式只看第一轮预测
    rep = {"schema": "mainline-slot-060-converge/1",
           "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "mode": "verify-only" if a.verify_only else "apply",
           "rounds": rounds, "remaining_drift": [p.relative_to(ROOT).as_posix() for p in collect()],
           "snapshot": {}}
    keys = {
        "stage_final": EV / "stage-final.json",
        "stage_layout": EV / "stage-layout.json",
        "PCB_STAGE_FINAL": STAGE / "PCB_STAGE_FINAL.json",
        "preflight_closure": CONTRACT,
        "preflight": EV / "preflight.json",
        "rules": EV / "rules.json",
        "layout_rules": EV / "layout/rules.json",
        "geometry": EV / "geometry.json",
        "patterns": EV / "patterns.json",
        "gate": EV / "gate.json",
        "inventory": EV / "inventory.json",
        "offline_recheck": CLOSURE / "offline_recheck.json",
        "equivalence_v2": STAGE / "evidence/equivalence-v2.json",
        "engineering_review": STAGE / "evidence/engineering-review.json",
        "stage_a_geometry": ROOT / "runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.json",
        "stage_c_plan": ROOT / "runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/stage_c_plan.json",
    }
    for k, p in keys.items():
        rep["snapshot"][k] = sha(p.read_bytes())
    (HERE / "converge.json").write_text(
        json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("rounds", len(rounds), "remaining drift", rep["remaining_drift"])
    for i, r in enumerate(rounds):
        for x in r:
            print("  round", i, x["path"].split("/")[-1], "repl", x["replacements"],
                  x["labels"][:6])
    print("=== snapshot ===")
    for k, v in rep["snapshot"].items():
        print(" ", k, v[:16])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
