"""按清单判定证据包缺项/字节一致性，并在隔离副本上验证清单完备性。

--self-test 会把清单里的文件复制成最小骨架，再跑真实 replay_all.py；
骨架能复放通过，才说明"干净环境取回证据包"这一步是可判定的。
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def sha(p):
    import hashlib
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def verify(root, manifest):
    root = Path(root).resolve()
    missing, mismatch, ok = [], [], 0
    for e in manifest["entries"]:
        f = root / e["path"]
        if not f.is_file():
            missing.append(e["path"])
        elif sha(f) != e["sha256"]:
            mismatch.append(e["path"])
        else:
            ok += 1
    return {"root": str(root), "total": manifest["total"], "ok": ok,
            "missing": missing, "sha_mismatch": mismatch,
            "verdict": "PASS" if not missing and not mismatch else "FAIL"}


def make_skeleton(dst, manifest, root):
    for e in manifest["entries"]:
        src, out = Path(root) / e["path"], dst / e["path"]
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, out)


def run_replay(root, out):
    cmd = [sys.executable, "-B", str(HERE / "replay_all.py"),
           "--root", str(root), "--out", str(out)]
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=str(HERE))
    return p.returncode, (p.stdout + p.stderr).strip()


def self_test(manifest):
    cases = []

    def add(name, status, expect):
        cases.append({"name": name, "status": status, "expect": expect})

    base = verify(ROOT, manifest)
    add("real_workspace_baseline", "PASS" if base["verdict"] == "PASS" else "FAIL", "no missing / no mismatch")
    with tempfile.TemporaryDirectory(prefix="evidence-pack-probe-") as td:
        tmp = Path(td)
        sk = tmp / "pack"
        make_skeleton(sk, manifest, ROOT)
        v = verify(sk, manifest)
        add("skeleton_matches_manifest", "PASS" if v["verdict"] == "PASS" else "FAIL", "exact SHA for every entry")
        code, tail = run_replay(sk, tmp / "replay_result.json")
        add("skeleton_replay_pass", "PASS" if code == 0 and "PASS_REPLAY_ONLY" in tail else "FAIL",
            "replay_all.py --root <skeleton> exits 0 with PASS_REPLAY_ONLY")
        if code != 0:
            rr = load(tmp / "replay_result.json")
            cases[-1]["failed_gates"] = [{"id": g["id"], "exit": g["exit"], "tail": g["tail"][-400:]}
                                         for g in rr.get("gates", []) if g["status"] == "FAIL"]
        target = sk / manifest["entries"][0]["path"]
        target.unlink()
        v2 = verify(sk, manifest)
        add("missing_file_rejected", "PASS" if v2["verdict"] == "FAIL" and target.relative_to(sk).as_posix() in v2["missing"] else "FAIL",
            "verify exits FAIL with the missing path listed")
        make_skeleton(sk, manifest, ROOT)
        t2 = sk / manifest["entries"][3]["path"]
        t2.write_bytes(t2.read_bytes() + b"\n")
        v3 = verify(sk, manifest)
        add("sha_mismatch_rejected", "PASS" if v3["verdict"] == "FAIL" and t2.relative_to(sk).as_posix() in v3["sha_mismatch"] else "FAIL",
            "verify exits FAIL with the tampered path listed")
        make_skeleton(sk, manifest, ROOT)
        (sk / "UNRELATED_FILE.txt").write_text("noise", encoding="utf-8")
        v4 = verify(sk, manifest)
        add("unrelated_file_ignored", "PASS" if v4["verdict"] == "PASS" else "FAIL", "extra files do not break verification")
    out = {"schema": "pulse-evidence-pack-probes-v1",
           "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "scope": "isolated skeleton copies; real workspace read-only",
           "probes": cases, "passed": sum(c["status"] == "PASS" for c in cases), "total": len(cases)}
    out["verdict"] = "PASS" if out["passed"] == out["total"] else "FAIL"
    (HERE / "evidence_pack_probes.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--manifest", default=str(HERE / "evidence_pack_manifest.json"))
    ap.add_argument("--out", default=str(HERE / "verification_result.json"))
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    m = load(a.manifest)
    v = verify(a.root, m)
    Path(a.out).write_text(json.dumps(v, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if a.self_test:
        p = self_test(m)
        print(f"self-test {p['verdict']} {p['passed']}/{p['total']}")
        for c in p["probes"]:
            print(f"  {c['status']:4} {c['name']}")
            if "tail" in c:
                print("    tail:", c["tail"][-600:])
    print(f"verify {v['verdict']}: {v['ok']}/{v['total']} ok, missing={len(v['missing'])}, mismatch={len(v['sha_mismatch'])}")
    if v["missing"]:
        print("  missing:", *v["missing"][:10], sep="\n    ")
    return 0 if v["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
