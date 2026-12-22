"""Upstream first-pass sealing: bind a CLI envelope to the exact PCB bytes.

``eda_first_pass.js`` runs inside the EDA editor and can report
``pcb_uuid`` / ``counts`` / ``drc`` / ``rat``, but it cannot hash the on-disk
PCB file reliably (the document-source view is truncated).  The host therefore
seals the envelope immediately after the CLI call: compute SHA-256 of the very
PCB bytes the CLI opened and write it into ``value.pcb_sha256``.

``blue_teardrop_rebuild.bind`` / ``validate`` refuse any envelope whose inner
digest is missing, malformed, or different from the input PCB.  This closes the
``counts_collision_mutated_pcb`` hole: aggregate counts cannot distinguish
"same counts, different content", so the content digest is now mandatory.

The seal is deliberately the *only* producer of this field: ``bind`` computes
its own outer SHA from whatever PCB it is given, which is exactly why an old
envelope could previously be re-labelled onto a mutated PCB.
"""
import argparse
import json
import re
from pathlib import Path

from contest_pins import require

import blue_teardrop_rebuild as bt

SHA_RE = re.compile(r"[0-9a-f]{64}")


def seal(pcb, envelope_path, out):
    """Return (and write) a CLI envelope sealed with the PCB content digest."""
    pcb = Path(pcb)
    require(pcb.is_file(), "PCB not found")
    raw = Path(envelope_path).read_text(encoding="utf-8")
    env = bt._load_json_record(raw)

    if not isinstance(env, dict) or env.get("ok") is not True:
        raise bt.GateBlocked("CLI envelope top-level not ok", "envelope_not_ok")
    value = env.get("value")
    if not isinstance(value, dict) or value.get("ok") is not True:
        raise bt.GateBlocked("CLI value.ok not true", "value_not_ok")

    ident = bt._identity(pcb)
    if value.get("pcb_uuid") != ident["pcb_uuid"]:
        raise bt.GateBlocked("CLI pcb_uuid does not match PCB", "inner_uuid_mismatch")

    declared = value.get("counts")
    if not isinstance(declared, dict):
        raise bt.GateBlocked("missing counts in CLI result", "counts_missing")
    for k, expected in bt._counts(pcb).items():
        got = declared.get(k)
        if type(got) is not int or got != expected:
            raise bt.GateBlocked(
                f"CLI counts.{k}={got!r} != native {expected} (wrong revision)",
                "counts_mismatch:" + k)

    existing = value.get("pcb_sha256")
    if existing is not None:
        if not isinstance(existing, str) or not SHA_RE.fullmatch(existing):
            raise bt.GateBlocked("existing pcb_sha256 malformed", "inner_sha_format")
        if existing != ident["pcb_sha256"]:
            raise bt.GateBlocked(
                "existing pcb_sha256 belongs to another revision", "inner_sha_mismatch")

    digest = ident["pcb_sha256"]
    value["pcb_sha256"] = digest
    env["value"] = value
    Path(out).write_text(json.dumps(env, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8")
    return dict(pcb_sha256=digest, pcb_uuid=ident["pcb_uuid"], counts=bt._counts(pcb))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pcb", type=Path, help="exact PCB bytes the CLI opened")
    ap.add_argument("envelope", type=Path, help="raw CLI first-pass capture")
    ap.add_argument("--out", type=Path, required=True, help="sealed envelope")
    args = ap.parse_args()
    print(json.dumps(seal(args.pcb, args.envelope, args.out), ensure_ascii=False))


if __name__ == "__main__":
    main()
