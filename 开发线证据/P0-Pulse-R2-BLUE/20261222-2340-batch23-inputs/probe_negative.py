"""Negative probes for the batch-2/3 backfill path (isolated temp fixtures)."""
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH1 = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs"
CONTRACT = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json"
spec = importlib.util.spec_from_file_location("apply_batch1", BATCH1 / "apply_batch1.py")
b1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b1)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def make_slot(tmp, tag, att, original=b"original bytes from responsible party\n"):
    folder = tmp / "inbox" / tag
    folder.mkdir(parents=True, exist_ok=True)
    orig = folder / "reply.pdf"
    orig.write_bytes(original)
    if att is not None:
        (folder / "attestation.json").write_text(json.dumps(att, ensure_ascii=False, indent=2), encoding="utf-8")
    return folder, orig


def check(tmp, tag, att, label, expect_ok, expect_reason=None):
    _, orig = make_slot(tmp, tag, att)
    entry, reasons = b1.validate_inbox(tag)
    ok = entry is not None
    hit = (expect_reason is None) or any(expect_reason in r for r in reasons)
    return {"name": label, "expect": "accept" if expect_ok else "reject",
            "status": "PASS" if (ok == expect_ok and hit) else "FAIL",
            "reasons": reasons, "entry": bool(entry)}


def main():
    out = {"schema": "batch23-negative-probes-v1",
           "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "scope": "isolated temp fixtures; real workspace read-only", "probes": []}
    before = sha(CONTRACT)
    with tempfile.TemporaryDirectory(prefix="batch23-probe-") as td:
        tmp = Path(td)
        b1.HERE = tmp
        b1.rel = lambda p: str(Path(p).resolve())
        template = json.loads((BATCH1 / "inbox/U1/attestation.template.json").read_text(encoding="utf-8-sig"))

        out["probes"].append(check(tmp, "t1", template, "template_placeholders_rejected", False, "original_file missing on disk"))
        out["probes"].append(check(tmp, "t2", None, "attestation_missing_rejected", False, "attestation.json missing"))
        bad = {"original_file": "reply.pdf", "signer": "XX", "date": "2026-12-23", "original_sha256": "abc"}
        out["probes"].append(check(tmp, "t3", bad, "sha_placeholder_rejected", False, "original_sha256 missing"))
        wrong = {"original_file": "reply.pdf", "signer": "XX 工艺", "date": "2026-12-23",
                 "original_sha256": "0" * 64}
        out["probes"].append(check(tmp, "t4", wrong, "original_sha_mismatch_rejected", False, "original SHA mismatch"))
        folder, orig = make_slot(tmp, "t5", None)
        good = {"original_file": "reply.pdf", "signer": "XX 工艺 / 李四", "date": "2026-12-23",
                "original_sha256": sha(orig)}
        (folder / "attestation.json").write_text(json.dumps(good, ensure_ascii=False, indent=2), encoding="utf-8")
        entry, reasons = b1.validate_inbox("t5")
        out["probes"].append({"name": "complete_attestation_accepted", "expect": "accept",
                              "status": "PASS" if entry else "FAIL", "reasons": reasons,
                              "entry": bool(entry)})

    # dry-run must not close any slot and must not touch the contract
    proc = subprocess.run([sys.executable, "-B", str(HERE / "apply_batch23.py")],
                          capture_output=True, text=True, cwd=str(ROOT))
    res = json.loads((HERE / "batch23_result.json").read_text(encoding="utf-8-sig"))
    dry_ok = (proc.returncode == 0 and res["mode"] == "dry_run" and
              all(not s["can_close"] for s in res["slots"].values()) and
              res["manifest_binding_ok"] and sha(CONTRACT) == before)
    out["probes"].append({"name": "dry_run_no_closure_no_contract_change", "expect": "accept",
                          "status": "PASS" if dry_ok else "FAIL",
                          "exit": proc.returncode, "contract_sha_unchanged": sha(CONTRACT) == before,
                          "can_close": {k: v["can_close"] for k, v in res["slots"].items()}})

    ok = sum(x["status"] == "PASS" for x in out["probes"])
    out["passed"], out["total"] = ok, len(out["probes"])
    out["verdict"] = "PASS" if ok == len(out["probes"]) else "FAIL"
    (HERE / "negative_probes.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"batch23 probes {out['verdict']} {ok}/{out['total']}")
    for x in out["probes"]:
        print(f"  {x['status']:4} {x['name']}")
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
