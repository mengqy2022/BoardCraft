"""Second-party rerun of the two P0.3 gates.

This probe is intentionally independent of tests/test_p03_gates.py: it builds
fresh CLI envelopes and fresh Gerber ZIP mutations, calls the hardened tools
directly, and writes raw verdicts to JSON. It only reads fixture files in the
isolated review copy; all mutations are written to a temporary directory.
"""
import argparse
import hashlib
import io
import json
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

COPY = Path("E:/Temp/BC-secondparty-jI7wH8/BoardCraft")
sys.path.insert(0, str(COPY / "tools"))

import eda_cli  # noqa: E402
import gerber_consistency as gc  # noqa: E402

FIX = COPY / "tests" / "fixtures" / "p03"
PCB = FIX / "PCB_B.epcb2"
GBL_ZIP = FIX / "B-bottom.GBL"
GBL_NAME = "Gerber_BottomLayer.GBL"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def gbl_text():
    with zipfile.ZipFile(GBL_ZIP) as z:
        return z.read(GBL_NAME).decode("ascii")


def pad_section(text):
    return text.split("G04 Pad Start*")[1].split("G04 Pad End*")[0]


def write_mutated_zip(path, text):
    with zipfile.ZipFile(GBL_ZIP) as src:
        entries = {n: src.read(n) for n in src.namelist()}
    entries[GBL_NAME] = text.encode("ascii")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in entries.items():
            z.writestr(name, data)
    Path(path).write_bytes(buf.getvalue())
    return path


def cli_gate():
    null_envelope = {
        "ok": True,
        "value": {
            "ok": True,
            "input": {"path": "probe.eprj3"},
            "summary": None,
        },
    }
    valid_envelope = {
        "ok": True,
        "value": {
            "ok": True,
            "input": {"path": "probe.eprj3"},
            "summary": {"error": 0, "warning": 0},
        },
    }
    null_result = {"rejected": False, "message": None}
    try:
        eda_cli.check(null_envelope, "second-party format validate", eda_cli.FORMAT_EXPECT)
    except RuntimeError as exc:
        null_result["rejected"] = True
        null_result["message"] = str(exc)

    valid_result = {"accepted": False, "detail": None}
    try:
        value = eda_cli.check(valid_envelope, "second-party format validate", eda_cli.FORMAT_EXPECT)
        valid_result["accepted"] = value.get("ok") is True
        valid_result["detail"] = value.get("summary")
    except RuntimeError as exc:
        valid_result["detail"] = str(exc)

    null_ok = null_result["rejected"] and "summary is not an object" in (null_result["message"] or "")
    return {
        "gate": "cli_summary_null",
        "null_summary": null_result,
        "valid_summary": valid_result,
        "verdict": "PASS" if null_ok and valid_result["accepted"] else "FAIL",
        "acceptance": "null summary rejected with explicit message; valid zero-counter summary accepted",
    }


def gerber_gate():
    clean = gc.check(PCB, GBL_ZIP)
    text = gbl_text()
    pad = pad_section(text)
    mutations = {
        "aperture_id_16_to_12": text.replace(pad, pad.replace("G54D16*", "G54D12*", 1), 1),
        "aperture_size_c16_1p7_to_2p2": text.replace("%ADD16C,1.7*%", "%ADD16C,2.2*%", 1),
        "pad_shape_d14_to_d16": text.replace(pad, pad.replace("G54D14*", "G54D16*", 1), 1),
        "aperture_shape_r14_to_c14": text.replace("%ADD14R,1.7X1.7*%", "%ADD14C,1.7*%", 1),
    }
    probes = {}
    with tempfile.TemporaryDirectory() as td:
        for name, mutated in mutations.items():
            tmp_zip = Path(td) / (name + ".zip")
            write_mutated_zip(tmp_zip, mutated)
            result = gc.check(PCB, tmp_zip)
            probes[name] = {
                "pass_gate": result["pass_gate"],
                "failures": result["failures"],
                "pad_shape_bad_count": len(result["pad_shape_bad"]),
            }
    clean_ok = clean["pass_gate"] and not clean["failures"]
    mutation_ok = all(
        (not p["pass_gate"]) and "pad_aperture_mismatch" in p["failures"]
        for p in probes.values()
    )
    return {
        "gate": "gerber_pad_aperture",
        "clean": {
            "pass_gate": clean["pass_gate"],
            "failures": clean["failures"],
            "via_count": clean["via_count"],
            "gerber_pad_flashes": clean["gerber_pad_flashes"],
            "native_bottom_pads": clean["native_bottom_pads"],
        },
        "mutations": probes,
        "verdict": "PASS" if clean_ok and mutation_ok else "FAIL",
        "acceptance": "clean passes; every pad aperture/shape/size mutation is rejected by pad_aperture_mismatch",
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    cli = cli_gate()
    gerber = gerber_gate()
    report = {
        "label": "second-party rerun of two P0.3 gates",
        "generated_utc": utc_now(),
        "independent_copy": str(COPY),
        "fixture_hashes": {
            "PCB_B.epcb2": sha256(PCB),
            "B-bottom.GBL": sha256(GBL_ZIP),
        },
        "tool_hashes": {
            "tools/eda_cli.py": sha256(COPY / "tools" / "eda_cli.py"),
            "tools/gerber_consistency.py": sha256(COPY / "tools" / "gerber_consistency.py"),
        },
        "gates": [gerber, cli],
        "overall": "PASS" if gerber["verdict"] == cli["verdict"] == "PASS" else "FAIL",
        "scope": "two hardened gates only; not a production release decision",
    }
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    print(text)
    return 0 if report["overall"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
