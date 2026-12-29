"""主线 A/B 的 USB1 槽孔 0.50x1.20 -> 0.60x1.20 最小裕度修正（幂等、可复跑）。

只改 3 个冻结主线文件：
  A = contest/BoardCraft/examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2
  B = runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/pcb/PCB1.epcb2
  P = contest/BoardCraft/profiles/pulse-land-patterns.json

PCB：4 个 USB1 槽 PAD 的 hole.height 19.685 mil (0.50 mm) -> 23.622 mil (0.600 mm)，
     每份恰好 4 处；其余全部字节不变。
P  ：C283540 的 4 行 OVAL_SLOT 槽宽 0.5 -> 0.6，并补 slot_width_revision 说明；
     与隔离候选 pulse-land-patterns.rev.json 逐字节一致。

用法：
  python -B apply_mainline_patch.py --verify-only   # 只读复核，不写
  python -B apply_mainline_patch.py --apply         # 执行（已应用则幂等跳过）
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BC = ROOT / "contest/BoardCraft"
sys.path.insert(0, str(BC / "tools"))
from land_patterns import inspect as inspect_patterns  # noqa: E402

A = BC / "examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2"
B = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/pcb/PCB1.epcb2"
P = BC / "profiles/pulse-land-patterns.json"
REV_P = HERE.parent / "20261224-0950-slot-060-revision/pulse-land-patterns.rev.json"
ISOLATED = HERE.parent / "20261224-0950-slot-060-revision/project/pcb/PCB1.epcb2"

OLD_HOLE = '"holeType":"SLOT","width":47.2441,"height":19.685}'
NEW_HOLE = '"holeType":"SLOT","width":47.2441,"height":23.622}'
EXPECTED = {
    "A": "0ee4813d49db598498e0b63171718c8f6f0d40623ceb99c38e9a7922b2686f32",
    "B": "0343af426f904608dfe89237bf2e5e55cf64f45fbb28be10b7ca43bf26b0cf26",
    "P": "9a1971000233fa2ed254b49ac136e029ba8d0bc772842e62397153b569c42566",
}
REVISION_NOTE = (
    "2026-12-24: slot_w 0.50 -> 0.60 mm per HRO REV. A original drawing (4x0.60 / 4x1.20), "
    "shell pad 1.00x1.70 unchanged; X annular ring 0.20 mm pending board-fab DFM confirmation"
)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def pcb_state(p):
    raw = Path(p).read_bytes()
    t = raw.decode("utf-8")
    return raw, t, t.count(OLD_HOLE), t.count(NEW_HOLE)


def patched_profile_bytes():
    """主线 profile 为 CRLF，隔离 rev profile 也是 CRLF；直接以已验证的 rev 字节同步，
    避免 json.dumps 重新序列化把行尾变成 LF 造成字节不一致。"""
    rev = load(REV_P)
    assert rev.keys() == load(P).keys(), "rev profile keys changed"
    usb = rev["parts"]["C283540"]
    rows = [r for r in usb["pads"] if r[1] == "OVAL_SLOT"]
    assert len(rows) == 4 and all(r[6] == 0.6 and r[7] == 1.2 and r[4] == 1.0 and r[5] == 1.7
                                  for r in rows), rows
    assert usb.get("slot_width_revision") == REVISION_NOTE
    # 除 4 处槽宽与新增 note 外，其余内容与主线 profile 完全一致
    base, r = load(P), json.loads(json.dumps(rev))
    for row in r["parts"]["C283540"]["pads"]:
        if row[1] == "OVAL_SLOT":
            row[6] = 0.5
    r["parts"]["C283540"].pop("slot_width_revision", None)
    assert r == base, "rev profile differs from main profile beyond the 4 slot widths + note"
    return REV_P.read_bytes()


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--verify-only", action="store_true")
    g.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    report = {"schema": "mainline-slot-060-merge/1",
              "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "mode": "verify-only" if a.verify_only else "apply",
              "patch": {"field": "PAD.hole.height of 4 USB1 shell slot PADs",
                        "before_mil": 19.685, "after_mil": 23.622,
                        "before_mm": 0.5, "after_mm": 0.6,
                        "per_pcb_count": 4,
                        "unchanged": "hole.width 47.2441 mil, defaultPad 39.3701x66.9291 mil, all coordinates, routes, vias, pours, teardrops"},
              "before": {"A_sha256": EXPECTED["A"], "B_sha256": EXPECTED["B"],
                         "P_sha256": EXPECTED["P"]},
              "files": {}, "actions": []}

    # 1. 前置：严格绑定冻结基线（或已应用后的新基线）
    for tag, p in (("A", A), ("B", B)):
        raw, t, nold, nnew = pcb_state(p)
        cur = hashlib.sha256(raw).hexdigest()
        st = {"path": p.relative_to(ROOT).as_posix(), "sha256_before_round": cur,
              "bytes": len(raw), "old_hole_count": nold, "new_hole_count": nnew}
        report["files"][tag] = st
        if nold == 0 and nnew == 4:
            st["state"] = "already_patched"
        elif nold == 4 and nnew == 0 and cur == EXPECTED[tag]:
            st["state"] = "pending_patch"
        else:
            raise SystemExit(f"ABORT: {tag} unexpected state: sha={cur} old={nold} new={nnew}")
        if a.apply and st["state"] == "pending_patch":
            out = t.replace(OLD_HOLE, NEW_HOLE)
            assert out.count(NEW_HOLE) == 4 and out.count(OLD_HOLE) == 0
            assert len(out.encode("utf-8")) == len(raw), "byte length must not change"
            p.write_bytes(out.encode("utf-8"))
            report["actions"].append(f"{tag}: applied 4 hole.height replacements")

    # 2. profile（只在未同步时写；同步结果与隔离 rev profile 逐字节比对）
    praw = P.read_bytes()
    pcur = hashlib.sha256(praw).hexdigest()
    prof = load(P)
    rows = [r for r in prof["parts"]["C283540"]["pads"] if r[1] == "OVAL_SLOT"]
    note = prof["parts"]["C283540"].get("slot_width_revision")
    pstate = ("already_synced" if len(rows) == 4 and all(r[6] == 0.6 for r in rows)
              and note == REVISION_NOTE else
              "pending_sync" if len(rows) == 4 and all(r[6] == 0.5 for r in rows)
              and pcur == EXPECTED["P"] and note is None else "unexpected")
    report["files"]["P"] = {"path": P.relative_to(ROOT).as_posix(),
                            "sha256_before_round": pcur, "bytes": len(praw),
                            "oval_slot_rows": len(rows), "slot_widths": [r[6] for r in rows],
                            "state": pstate}
    if pstate == "unexpected":
        raise SystemExit(f"ABORT: profile unexpected state: sha={pcur} widths={[r[6] for r in rows]} note={note}")
    if a.apply and pstate == "pending_sync":
        out = patched_profile_bytes()
        assert out == REV_P.read_bytes(), "synced profile must equal isolated rev profile byte-for-byte"
        assert hashlib.sha256(out).hexdigest() == sha(REV_P)
        P.write_bytes(out)
        report["actions"].append("P: synced 4 OVAL_SLOT slot widths + slot_width_revision (equals isolated rev profile)")

    # 3. 复核（只读）
    for tag, p in (("A", A), ("B", B)):
        raw, t, nold, nnew = pcb_state(p)
        report["files"][tag].update({"sha256_after_round": hashlib.sha256(raw).hexdigest(),
                                     "bytes_after_round": len(raw),
                                     "old_hole_count_after": nold, "new_hole_count_after": nnew})
    praw = P.read_bytes()
    report["files"]["P"].update({"sha256_after_round": hashlib.sha256(praw).hexdigest(),
                                 "bytes_after_round": len(praw),
                                 "equals_isolated_rev_profile": praw == REV_P.read_bytes()})
    pattern = inspect_patterns(A, P, required=("USB1", "LED1", "SW1", "SW2"))
    report["land_patterns_inspect"] = {
        "status": pattern["status"], "pads": pattern["pads"],
        "differences": pattern["differences"], "checked_refs": list(pattern["checked"]),
        "blocked": pattern["blocked"], "production_release": pattern["production_release"]}
    report["isolated_candidate_equals_patched_A"] = ISOLATED.read_bytes() == A.read_bytes()
    report["new_sha"] = {"A": report["files"]["A"]["sha256_after_round"],
                         "B": report["files"]["B"]["sha256_after_round"],
                         "P": report["files"]["P"]["sha256_after_round"]}

    if a.apply:
        assert all(report["files"][t]["old_hole_count_after"] == 0
                   and report["files"][t]["new_hole_count_after"] == 4
                   and report["files"][t]["bytes_after_round"] == report["files"][t]["bytes"]
                   for t in ("A", "B")), "PCB patch verification failed"
        assert report["files"]["P"]["equals_isolated_rev_profile"], "profile != isolated rev profile"
        assert report["isolated_candidate_equals_patched_A"], "patched A != isolated candidate PCB"
    else:
        assert all(report["files"][t]["state"] in ("pending_patch", "already_patched") for t in ("A", "B"))
    # profile 未同步时，land_patterns 应报 differences；同步后才应 matched
    if report["files"]["P"]["state"] == "already_synced":
        assert pattern["status"] == "matched" and pattern["differences"] == 0, "land_patterns not matched"
    report["verdict"] = ("MAINLINE_A_B_PROFILE_PATCHED_VERIFIED" if a.apply
                         else "VERIFY_ONLY_PRE_APPLY_CONSISTENT")
    (HERE / "merge.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
    print("actions:", report["actions"])
    for t in ("A", "B", "P"):
        f = report["files"][t]
        print(t, f["state"], "sha", f["sha256_after_round"][:16], "bytes", f["bytes_after_round"],
              "old/new", f.get("old_hole_count_after"), f.get("new_hole_count_after"))
    print("profile==isolated rev:", report["files"]["P"]["equals_isolated_rev_profile"])
    print("patched A==isolated candidate PCB:", report["isolated_candidate_equals_patched_A"])
    print("land_patterns:", pattern["status"], "pads", pattern["pads"],
          "differences", pattern["differences"], "production_release", pattern["production_release"])
    print("verdict:", report["verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
