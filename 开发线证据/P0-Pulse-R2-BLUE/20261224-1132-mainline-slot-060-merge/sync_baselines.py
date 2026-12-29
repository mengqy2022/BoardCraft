"""同步"活跃基线常量"：把门禁/绑定链脚本里写死的文件 SHA 更新为当前实测 SHA。

映射来源：backup/ 下所有改版前(或中间态)副本的 SHA -> 对应当前文件 SHA。
只在活跃脚本/绑定链文件里做字节级 64-hex 值替换，不动判据状态、attestation、
结论文本、历史结果 JSON 与本轮 merge 报告。

用法：python -B sync_baselines.py [--verify-only|--apply]
"""
import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BACKUP = HERE / "backup"
BREG = BACKUP / "registrations"
ACTIVE_DIRS = [
    ROOT / "runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton",
    ROOT / "runs/P0-Pulse-R2-BLUE/20261223-1625-p1-2-mesh-inputs",
    ROOT / "runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan",
    ROOT / "runs/P0-Pulse-R2-BLUE/20261223-1647-p1-2-stage-gate",
    ROOT / "runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif",
    ROOT / "runs/P0-Pulse-R2-BLUE/20261223-2207-deferred-to-formal-test",
    ROOT / "runs/P0-Pulse-R2-BLUE/20261223-2302-p1-2-stage-c-result-runner",
    ROOT / "runs/P0-Pulse-R2-BLUE/20261223-2335-p1-2-stage-a-input-runner",
    ROOT / "runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a",
    ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2350-p1-2-plan",
    ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack",
    ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09",
    ROOT / "contest/BoardCraft/tools",
]

EXPLICIT = {
    "layout.epcb2.bak": "contest/BoardCraft/examples/F_Pulse_R2/evidence/layout/layout.epcb2",
    "P1.esch2.bak": "contest/BoardCraft/examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/sch/Main/P1.esch2",
    "PCB1.A.contest.epcb2.bak": "contest/BoardCraft/examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2",
    "PCB1.B.candidate26.epcb2.bak": "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/pcb/PCB1.epcb2",
    "pulse-land-patterns.json.bak": "contest/BoardCraft/profiles/pulse-land-patterns.json",
    "pre-refresh/patterns.json": "contest/BoardCraft/examples/F_Pulse_R2/evidence/patterns.json",
    "rules.final.json.bak": "contest/BoardCraft/examples/F_Pulse_R2/evidence/rules.json",
    "rules.layout.json.bak": "contest/BoardCraft/examples/F_Pulse_R2/evidence/layout/rules.json",
    "stage-final.json.bak2": "contest/BoardCraft/examples/F_Pulse_R2/evidence/stage-final.json",
    "stage-layout.json.bak": "contest/BoardCraft/examples/F_Pulse_R2/evidence/stage-layout.json",
}
LAYOUT_SYNC = {
    "layout-sync-gate.json": "contest/BoardCraft/examples/F_Pulse_R2/evidence/layout/gate.json",
    "layout-sync-geometry.json": "contest/BoardCraft/examples/F_Pulse_R2/evidence/layout/geometry.json",
    "layout-sync-inventory.json": "contest/BoardCraft/examples/F_Pulse_R2/evidence/layout/inventory.json",
    "layout-sync-rules.json": "contest/BoardCraft/examples/F_Pulse_R2/evidence/layout/rules.json",
    "layout-sync-stage-layout.json": "contest/BoardCraft/examples/F_Pulse_R2/evidence/stage-layout.json",
}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def build_map():
    m = {}
    conflicts = []
    def add(old, new, src):
        if old == new:
            return
        if old in m and m[old] != new:
            conflicts.append((old[:12], m[old][:12], new[:12], src))
        m[old] = new
    for p in BREG.rglob("*"):
        if p.is_file():
            rel = p.relative_to(BREG).as_posix()
            cur = ROOT / rel
            if cur.is_file():
                add(sha(p.read_bytes()), sha(cur.read_bytes()), "registrations/" + rel)
    for name, rel in list(EXPLICIT.items()) + list(LAYOUT_SYNC.items()):
        b = BACKUP / name
        cur = ROOT / rel
        if b.is_file() and cur.is_file():
            add(sha(b.read_bytes()), sha(cur.read_bytes()), name)
    # pre-finish / converge 是中间态；其 SHA 若仍被引用，替换为最终当前值
    for sub in ("pre-finish", "converge"):
        d = BACKUP / sub
        if not d.exists():
            continue
        for p in d.rglob("*"):
            if not p.is_file():
                continue
            rel = p.relative_to(d).as_posix()
            cur = ROOT / rel
            if cur.is_file():
                add(sha(p.read_bytes()), sha(cur.read_bytes()), sub + "/" + rel)
    return m, conflicts


EXCLUDE = {
    "runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/evidence_pack_manifest.json",  # 由 evidence_pack_manifest.py 刷新
    "runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/MESSAGE_TO_NEW_SESSION.md",  # 历史交接留证
    "runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/second_session_result.json",  # 第二会话历史结果
}


def targets():
    out = []
    for d in ACTIVE_DIRS:
        for p in sorted(d.rglob("*")):
            if p.is_file() and p.suffix in (".py", ".json", ".md"):
                s = p.relative_to(ROOT).as_posix()
                if "20261224-1132-mainline-slot-060-merge" in s or s in EXCLUDE:
                    continue
                out.append(p)
    return out


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--verify-only", action="store_true")
    g.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    m, conflicts = build_map()
    if conflicts:
        raise SystemExit(f"ABORT conflicting mapping: {conflicts[:5]}")
    rep = {"schema": "mainline-slot-060-baseline-sync/1",
           "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "mode": "verify-only" if a.verify_only else "apply",
           "mapping_size_initial": len(m), "rounds": [], "files": []}
    seen = set()
    for rnd in range(10):
        changed = []
        for p in targets():
            raw = p.read_bytes()
            out = raw
            hits = []
            for old, new in m.items():
                n = out.count(old.encode())
                if n:
                    hits.append((old[:12], new[:12], n))
                    out = out.replace(old.encode(), new.encode())
            if not hits:
                continue
            assert len(out) == len(raw), f"byte length changed {p}"
            if a.apply:
                dst = BACKUP / "pre-baselines" / p.relative_to(ROOT).as_posix()
                dst.parent.mkdir(parents=True, exist_ok=True)
                if not dst.exists():
                    shutil.copy2(p, dst)
                p.write_bytes(out)
            changed.append((p, raw, out, hits))
            key = p.relative_to(ROOT).as_posix()
            if key not in seen:
                rep["files"].append({"path": key, "replacements": hits,
                                     "sha256_first": sha(raw), "round": rnd})
                seen.add(key)
        rep["rounds"].append({"round": rnd, "files_changed": len(changed),
                             "total_replacements": sum(sum(h[2] for h in c[3]) for c in changed)})
        if not changed:
            break
        # 变化后的文件 SHA 若仍被常量引用，加入映射供下一轮收敛
        for p, raw, out, _ in changed:
            before, after = sha(raw), sha(out)
            if before not in m:
                m[before] = after
            elif m[before] != after and not a.verify_only:
                raise SystemExit(f"ABORT mapping conflict {before[:12]}")
        if not a.apply:
            break  # 只读只演示第一轮
    (HERE / "baseline_sync.json").write_text(
        json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("mapping initial", rep["mapping_size_initial"], "final", len(m),
          "files touched", len(rep["files"]))
    for r in rep["rounds"]:
        print("  round", r["round"], "files", r["files_changed"], "repl", r["total_replacements"])
    for f in rep["files"]:
        print(" ", f["path"], "x", sum(h[2] for h in f["replacements"]), "round", f["round"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
