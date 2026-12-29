"""Negative probes for replay_all.py: prove the replay pack rejects tampering.

Runs against isolated temporary fixtures only; the real workspace is read-only.
"""
import importlib.util
import json
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("replay_all", HERE / "replay_all.py")
ra = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ra)
P = ra.paths(HERE.parents[2])
GATES = []


def fresh_stage(tmp):
    """Copy stage record + every artifact into an isolated skeleton."""
    import hashlib
    d = ra.load(P["stage"])
    sd = tmp / "stage"
    sd.mkdir(parents=True)
    for name, a in d["artifacts"].items():
        src = P["stage_dir"] / a["path"]
        dst = sd / a["path"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    (sd / "PCB_STAGE_FINAL.json").write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    p = dict(P)
    p["stage_dir"] = sd
    p["stage"] = sd / "PCB_STAGE_FINAL.json"
    return p, d


def write_stage(p, d):
    p["stage"].write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def probe(name, fn, expect_label):
    try:
        errors = fn()
    except Exception as e:
        return {"name": name, "status": "ERROR", "detail": repr(e), "expect": expect_label}
    hit = any(expect_label in e for e in errors)
    return {"name": name, "status": "PASS" if hit else "FAIL",
            "expect_label": expect_label, "errors": errors}


def main():
    out = {"schema": "replay-pack-negative-probes-v1",
           "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "scope": "isolated temporary fixtures; real workspace untouched", "probes": []}
    with tempfile.TemporaryDirectory(prefix="replay-probe-") as td:
        tmp = Path(td)

        # baseline: real artifacts must pass
        arts, e = ra.check_artifacts(P)
        out["probes"].append({"name": "baseline_real_artifacts", "status": "PASS" if not e else "FAIL",
                              "expect_label": None, "errors": e, "artifacts": len(arts)})
        _, e = ra.check_evidence(P)
        out["probes"].append({"name": "baseline_real_evidence", "status": "PASS" if not e else "FAIL",
                              "expect_label": None, "errors": e})
        hold, e = ra.check_hold(P, GATES)
        out["probes"].append({"name": "baseline_real_hold", "status": "PASS" if not e else "FAIL",
                              "expect_label": None, "errors": e, "detail": hold})

        # 1: artifact sha mismatch
        p, d = fresh_stage(tmp / "sha")
        key = next(iter(d["artifacts"]))
        d["artifacts"][key]["sha256"] = "0" * 64
        write_stage(p, d)
        out["probes"].append(probe("artifact_sha_mismatch", lambda: ra.check_artifacts(p)[1], "sha_mismatch"))

        # 2: artifact file missing
        p, d = fresh_stage(tmp / "missing")
        key = next(iter(d["artifacts"]))
        (p["stage_dir"] / d["artifacts"][key]["path"]).unlink()
        out["probes"].append(probe("artifact_missing", lambda: ra.check_artifacts(p)[1], "missing"))

        # 3: evidence file missing
        p2 = dict(P)
        p2["curves"] = tmp / "no-such-curves.json"
        out["probes"].append(probe("evidence_missing", lambda: ra.check_evidence(p2)[1], "missing"))

        # 4: production_release flipped true
        p3 = dict(P)
        pf = ra.load(P["preflight"])
        pf["production_release"] = True
        fake = tmp / "preflight_release.json"
        fake.write_text(json.dumps(pf, ensure_ascii=False, indent=2), encoding="utf-8")
        p3["preflight"] = fake
        out["probes"].append(probe("fake_production_release", lambda: ra.check_hold(p3, GATES)[1], "hold_violation"))

        # 7: effective_uf filled from a datasheet page
        p5 = dict(P)
        pf2 = ra.load(P["preflight"])
        pf2["capacitors"][0]["effective_uf"] = 4.7
        fake3 = tmp / "preflight_effective.json"
        fake3.write_text(json.dumps(pf2, ensure_ascii=False, indent=2), encoding="utf-8")
        p5["preflight"] = fake3
        out["probes"].append(probe("fake_effective_uf", lambda: ra.check_hold(p5, GATES)[1], "hold_violation"))

    ok = sum(x["status"] == "PASS" for x in out["probes"])
    out["passed"] = ok
    out["total"] = len(out["probes"])
    out["verdict"] = "PASS" if ok == len(out["probes"]) else "FAIL"
    (HERE / "negative_probes.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"negative probes {out['verdict']} {ok}/{out['total']}")
    for x in out["probes"]:
        print(f"  {x['status']:4} {x['name']}")
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
