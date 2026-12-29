"""Verify the U1/U2 attestation templates against the REAL apply_batch1 logic.

Runs in isolated temp dirs only; never writes into the production inbox/ or
the closure contract.  Three cases per slot:
  1. template copied verbatim as attestation.json -> must NOT be closable;
  2. dummy original present but SHA still a placeholder -> must NOT be closable;
  3. fully filled attestation with real SHA -> must be accepted (format compatible).
"""
import hashlib
import importlib.util
import json
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
BATCH = HERE.parent
FIELDS = {"original_file", "signer", "date", "original_sha256"}

spec = importlib.util.spec_from_file_location("apply_batch1", BATCH / "apply_batch1.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write_att(folder, data):
    (folder / "attestation.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


report = {
    "schema": "attestation-template-probe-v1",
    "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "module": str(BATCH / "apply_batch1.py"),
    "module_sha256": digest(BATCH / "apply_batch1.py"),
    "isolated": True,
    "slots": {},
    "errors": [],
}

for cid in ("U1", "U2"):
    tag = cid
    tpl = BATCH / "inbox" / tag / "attestation.template.json"
    tpl_data = json.loads(tpl.read_text(encoding="utf-8"))
    slot = {
        "template": str(tpl.relative_to(BATCH)),
        "template_sha256": digest(tpl),
        "fields": sorted(tpl_data),
        "strict_fields_ok": set(tpl_data) == FIELDS,
        "all_values_are_placeholders": all(str(v).startswith("<填：") for v in tpl_data.values()),
        "negative_placeholder_only": None,
        "negative_sha_placeholder": None,
        "positive_filled": None,
    }
    if not slot["strict_fields_ok"] or not slot["all_values_are_placeholders"]:
        report["errors"].append(f"{cid}: template field set / placeholder discipline violated")

    with tempfile.TemporaryDirectory(prefix=f"attprobe-{cid}-") as td:
        root = Path(td)
        folder = root / "inbox" / tag
        folder.mkdir(parents=True)
        m.HERE, m.ROOT = root, root  # keep rel() resolvable inside the temp sandbox

        # case 1: verbatim template, no original on disk
        shutil.copy(tpl, folder / "attestation.json")
        entry, reasons = m.validate_inbox(tag)
        slot["negative_placeholder_only"] = {
            "can_close": entry is not None, "reasons": reasons,
            "expected_reject": entry is None and any("original_file missing on disk" in r for r in reasons),
        }
        if not slot["negative_placeholder_only"]["expected_reject"]:
            report["errors"].append(f"{cid}: verbatim template was not rejected")

        # case 2: original exists, SHA still placeholder
        original = folder / "dummy_original.pdf"
        original.write_bytes(b"probe fixture - NOT a supplier original\n")
        filled = dict(tpl_data)
        filled["original_file"] = original.name
        filled["signer"] = "探针夹具（非责任方）"
        filled["date"] = "2026-12-23"
        write_att(folder, filled)
        entry, reasons = m.validate_inbox(tag)
        slot["negative_sha_placeholder"] = {
            "can_close": entry is not None, "reasons": reasons,
            "expected_reject": entry is None and any("original_sha256" in r or "SHA mismatch" in r for r in reasons),
        }
        if not slot["negative_sha_placeholder"]["expected_reject"]:
            report["errors"].append(f"{cid}: placeholder SHA was not rejected")

        # case 3: fully filled with real SHA (format compatibility, still isolated)
        filled["original_sha256"] = digest(original)
        write_att(folder, filled)
        entry, reasons = m.validate_inbox(tag)
        slot["positive_filled"] = {
            "can_close": entry is not None, "reasons": reasons,
            "attestation": entry.get("attestation") if entry else None,
            "sha_matches_disk": bool(entry and entry["sha256"] == digest(original)),
            "expected_accept": bool(entry and entry["attestation"] == {
                "signer": filled["signer"], "date": filled["date"],
                "original_sha256": filled["original_sha256"]}),
        }
        if not slot["positive_filled"]["expected_accept"] or not slot["positive_filled"]["sha_matches_disk"]:
            report["errors"].append(f"{cid}: fully filled template was not accepted")
        report["slots"][cid] = slot

report["overall"] = "PASS" if not report["errors"] else "FAIL"
out = HERE / "probe_attestation_template.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(report["overall"], {k: {
    "placeholder_reject": v["negative_placeholder_only"]["expected_reject"],
    "sha_reject": v["negative_sha_placeholder"]["expected_reject"],
    "filled_accept": v["positive_filled"]["expected_accept"],
} for k, v in report["slots"].items()})
if report["errors"]:
    print("errors:", report["errors"])
raise SystemExit(0 if not report["errors"] else 1)
